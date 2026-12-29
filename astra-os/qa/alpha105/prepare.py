import pathlib,zipfile,hashlib,shutil,json
root=pathlib.Path('.').resolve(); archive=root/'astra-os/downloads/AstraOS-Dot-Linux-1.0.4-beta1.zip'; patch=root/'astra-os/qa/alpha105'; output=root/'qa-build/Astra-Dot'
assert hashlib.sha256(archive.read_bytes()).hexdigest()=='3e34bfb69bd3cea6fd89509dd12dc863bf82c156cf50aa8960cf17e300548e43'
with zipfile.ZipFile(archive) as z:
 assert all(not n.startswith('/') and '..' not in pathlib.PurePosixPath(n).parts for n in z.namelist());z.extractall(output.parent)
for p in patch.rglob('*'):
 if p.is_file() and (p.relative_to(patch).parts[0]=='app' or p.name in {'build.py','test_core.py','test_local_client.py','test_qwen_real.py','test_regression.py','QA-ALPHA1-RU.md','QA-ASTRA-CORE-RU.md'}):
  dest=output/p.relative_to(patch);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)
manifest=output/'inputs.json'; data=json.loads(manifest.read_text());
for p in (patch/'app').rglob('*'):
 if p.is_file(): data[str(p.relative_to(patch))]=''
for name in data:data[name]=hashlib.sha256((output/name).read_bytes()).hexdigest()
manifest.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
