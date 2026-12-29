import pathlib,zipfile,hashlib,shutil,json
root=pathlib.Path('.').resolve(); archive=root/'upstream-rc3/AstraOS-Dot-Linux-1.1.0-rc3.zip'; patch=root/'astra-os/qa/linux110rc4'; output=root/'qa-build/Astra-Dot'
expected='a3193a64c859f6308c50e013038280c31eced9911197dde919683c0ce49fa456'
assert hashlib.sha256(archive.read_bytes()).hexdigest()==expected
with zipfile.ZipFile(archive) as z:
 assert all(not n.startswith('/') and '..' not in pathlib.PurePosixPath(n).parts for n in z.namelist());z.extractall(output.parent)
for p in patch.rglob('*'):
 if p.is_file() and (p.relative_to(patch).parts[0]=='app' or p.name in {'build.py','test_contract.py','test_regression.py','test_memory_rc3.py','test_core_rc3.py','test_memory_hardening.py','QA-RC4-RU.md','DOT-RU.txt'}):
  dest=output/p.relative_to(patch);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)
shutil.copyfile(patch/'local_engine.py',output/'app/local_engine.py')
manifest=output/'inputs.json'; data=json.loads(manifest.read_text());
if (patch/'app').is_dir():
 for p in (patch/'app').rglob('*'):
  if p.is_file(): data[str(p.relative_to(patch))]=''
for name in data:data[name]=hashlib.sha256((output/name).read_bytes()).hexdigest()
manifest.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
