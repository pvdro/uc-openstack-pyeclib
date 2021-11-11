import argparse
import base64
import errno
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile


if 'LD_LIBRARY_PATH' in os.environ:
    os.environ['LD_LIBRARY_PATH'] += ':/usr/lib'
else:
    os.environ['LD_LIBRARY_PATH'] = '/usr/lib'


def locate_library(name):
    expr = r'[^\(\)\s]*lib%s\.[^\(\)\s]*' % re.escape(name)
    cmd = ['ld', '-t']
    libpath = os.environ.get('LD_LIBRARY_PATH')
    if libpath:
        for d in libpath.split(':'):
            cmd.extend(['-L', d.rstrip('/')])
    cmd.extend(['-o', os.devnull, '-l%s' % name])
    try:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE,
                             universal_newlines=True)
        out, _ = p.communicate()
        if hasattr(os, 'fsdecode'):
            out = os.fsdecode(out)
        res = re.search(expr, out)
        if res:
            return os.path.realpath(res.group(0))
    except Exception:
        pass


def build_wheel(src_dir):
    tmp = tempfile.mkdtemp()
    try:
        #subprocess.check_call([sys.executable, '-m', 'pip', 'wheel', src_dir, '-w', tmp])
        subprocess.check_call([sys.executable, 'setup.py', 'bdist_wheel', '-d', tmp, '--py-limited-api=cp35'], cwd=src_dir)
        files = os.listdir(tmp)
        assert len(files) == 1, files
        return os.path.join(tmp, files[0])
    except Exception:
        shutil.rmtree(tmp)
        raise


def repack_wheel(whl, out_whl=None):
    if out_whl is None:
        out_whl = whl

    tmp = unpack_wheel(whl)
    try:
        relocate_libs(tmp)
        rebuild_dist_info_record(tmp)
        build_zip(tmp, out_whl)
    finally:
        shutil.rmtree(tmp)


def unpack_wheel(whl):
    tmp = tempfile.mkdtemp()
    try:
        zf = zipfile.ZipFile(whl, 'r')
        zf.extractall(tmp)
        return tmp
    except Exception:
        shutil.rmtree(tmp)
        raise


def relocate_libs(tmp):
    all_libs = [os.path.join(tmp, lib)
                for lib in os.listdir(tmp) if '.so' in lib]
    for lib in all_libs:  # NB: pypy builds may create multiple .so's
        subprocess.check_call([
            'patchelf', '--set-rpath', '$ORIGIN/pyeclib.libs', lib])

    # Be sure to move liberasurecode first,
    # so we can fix its links to the others
    relocated_libec = inject_lib(tmp, locate_library('erasurecode'), all_libs)
    subprocess.check_call([
        'patchelf', '--set-rpath', '$ORIGIN', relocated_libec])

    inject_lib(tmp, locate_library('nullcode'), all_libs)
    inject_lib(tmp, locate_library('Xorcode'), all_libs)
    inject_lib(tmp, locate_library('erasurecode_rs_vand'), all_libs)

    # Nobody actually links against this, but we want it anyway
    isal = locate_library('isal')
    if isal:
        inject_lib(tmp, isal, all_libs)


def inject_lib(whl_dir, src_lib, all_libs=None):
    try:
        os.mkdir(os.path.join(whl_dir, 'pyeclib.libs'))
    except OSError as e:
        if e.errno != errno.EEXIST:
            raise

    name, _, version = os.path.basename(src_lib).partition('.so')
    major = '.'.join(version.split('.', 2)[:2])
    old_lib = name + '.so' + major
    new_lib = name + '-pyeclib.so' + major

    print('Injecting ' + new_lib)
    relocated = os.path.join(whl_dir, 'pyeclib.libs', new_lib)
    shutil.copy2(src_lib, relocated)
    subprocess.check_call(['patchelf', '--set-soname', new_lib, relocated])

    if all_libs:
        # Fix linkage in the libs already moved -- this is mainly an issue for
        # liberasurecode.so. Jerasure *would* need it for GF-Complete, but it
        # seems unlikely we'd be able to include those any time soon
        subprocess.check_call([
            'patchelf', '--replace-needed', old_lib, new_lib] + all_libs)
        all_libs.append(relocated)

    return relocated


def rebuild_dist_info_record(tmp):
    tmp = tmp.rstrip('/') + '/'
    dist_info_dir = [d for d in os.listdir(tmp) if d.endswith('.dist-info')]
    assert len(dist_info_dir) == 1, dist_info_dir
    record_file = os.path.join(tmp, dist_info_dir[0], 'RECORD')
    with open(record_file, 'w') as fp:
        for dir_path, _, files in os.walk(tmp):
            for file in files:
                file = os.path.join(dir_path, file)
                if file == record_file:
                    fp.write(file[len(tmp):] + ',,\n')
                    continue
                hsh, sz = sha256(file)
                fp.write('%s,sha256=%s,%d\n' % (file[len(tmp):], hsh, sz))


def sha256(file):
    hasher = hashlib.sha256()
    sz = 0
    with open(file, 'rb') as fp:
        for chunk in iter(lambda: fp.read(128 * 1024), b''):
            hasher.update(chunk)
            sz += len(chunk)
    hsh = base64.urlsafe_b64encode(hasher.digest())
    return hsh.decode('ascii').strip('='), sz


def build_zip(tmp, out_file):
    tmp = tmp.rstrip('/') + '/'
    with zipfile.ZipFile(out_file, 'w') as zf:
        for dir_path, _, files in os.walk(tmp):
            for file in files:
                file = os.path.join(dir_path, file)
                zf.write(file, file[len(tmp):])


def repair_wheel(whl):
    whl_dir = os.path.dirname(whl)
    subprocess.check_call([
        'auditwheel', 'repair', whl, '-w', whl_dir])
    wheels = [f for f in os.listdir(whl_dir) if f != os.path.basename(whl)]
    assert len(wheels) == 1, wheels
    return os.path.join(whl_dir, wheels[0])


def fix_ownership(whl):
    uid = os.environ.get('UID', '1000')
    os.chown(repaired_whl, int(uid), int(os.environ.get('GID', uid)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('src_dir')
    parser.add_argument('-w', '--wheel-dir', default='.')
    args = parser.parse_args()
    whl = build_wheel(args.src_dir)
    whl_dir = os.path.dirname(whl)
    try:
        repack_wheel(whl)
        repaired_whl = repair_wheel(whl)
        fix_ownership(repaired_whl)
        shutil.move(repaired_whl, os.path.join(args.wheel_dir, os.path.basename(repaired_whl)))
    finally:
        shutil.rmtree(whl_dir)
