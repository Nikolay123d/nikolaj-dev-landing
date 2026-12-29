from pathlib import Path
p=Path('astra-os/qa/test_home_v3.cjs');s=p.read_text()
def swap(old,new):
 global s
 assert s.count(old)==1,(old,s.count(old))
 s=s.replace(old,new)
assert s.count("document.querySelectorAll('#dots button').length===6")==2
s=s.replace("document.querySelectorAll('#dots button').length===6","document.querySelectorAll('#dots button').length===8")
swap("p.locator('#dots button').nth(3).click()","p.locator('#dots button').nth(7).click()")
swap("includes('Характер')","includes('Планировщик')")
swap("includes('RC14')","includes('RC18')")
# Keep RC1 archive links and add exact RC2 direct-only synthetic transfer.
url="https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc2/AstraOS-1.1.1-rc2-Windows-x64.exe"
old="  let p=await context.newPage();"
swap(old, f"  await context.route('{url}',async route=>await route.fulfill({{status:200,headers:{{'Content-Type':'application/octet-stream','Content-Disposition':'attachment; filename=AstraOS-1.1.1-rc2-Windows-x64.exe'}},body:Buffer.from('MZ synthetic test download')}}));\n"+old)
swap("details:not(.test-release) summary","details.fold summary")
swap("details:not(.test-release) code","details.fold code")
# Scope ordinary SHA selector explicitly to first direct child, new RC2 panel has a nested proof.
swap("locator('details.fold summary')","locator(':scope > .release-proof-row details.fold summary')")
swap("locator('details.fold code')","locator(':scope > .release-proof-row details.fold code')")
old="  await p.locator('.test-release summary').click();await p.locator('.test-release a[role=button]').click();"
swap(old,"  await p.locator('#windows-rc2 a[data-experimental=true]').click();assert(!(await p.locator('#acceptTerms').isChecked()));assert((await p.locator('#gateInfo').innerText()).includes('RC2'));")
swap("const [rc1]=await Promise.all","const [rc2]=await Promise.all")
swap("await rc1.path();","assert.equal(rc2.suggestedFilename(),'AstraOS-1.1.1-rc2-Windows-x64.exe');await rc2.path();")
swap("separate Windows RC1 direct GitHub gate, no analytics","separate Windows RC2 direct GitHub gate, synthetic transfer, no analytics")
swap("assert((await p.locator('#releaseList').innerText()).includes('1.1.1 RC1'));","assert((await p.locator('#releaseList').innerText()).includes('1.1.1 RC1'));assert((await p.locator('#releaseList').innerText()).includes('1.1.1 RC2'));assert((await p.locator('#releaseList a').evaluateAll(a=>a.map(x=>x.href))).includes('https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc1'));")
# Main user's unchanged RC2 layout may be taller than v3 original at narrow widths.
# Keep exact original visual size threshold, fail the stage rather than silently relaxing.
# Measure accessibly sized primary actions and keep the original 844px test.
swap("assert.equal(d.heights.length,6);", "assert.equal(d.heights.length,6);if(width>=360&&width<=430){const actions=await p.locator('#download .btn.primary,#windows-rc2 .win-rc-button').evaluateAll(nodes=>nodes.map(x=>Math.round(x.getBoundingClientRect().height)));assert(actions.length===3&&actions.every(x=>x>=44),JSON.stringify(actions));await p.locator('#download').screenshot({path:path.join(evidence,'download-'+width+'.png')})}")
swap("assert(!(await p.locator('#acceptArchive').isChecked()));", "assert(!(await p.locator('#acceptArchive').isChecked()));const archivedRC1=p.locator('#releaseList details.release').filter({has:p.locator('summary strong').filter({hasText:/^1[.]1[.]1 RC1$/})});assert.equal(await archivedRC1.count(),1);assert.equal(await archivedRC1.locator('button[data-download]').count(),0);")
# Stronger exact updated legal text (Russian adjective inflection differs).
swap("assert((await p.locator('#gateInfo').innerText()).includes('некоммерческого'));","const caveat=await p.locator('#gateInfo').innerText();assert(/некоммерческ/i.test(caveat)&&caveat.includes('Silero CC BY-NC 4.0')&&caveat.includes('без цифровой подписи')&&caveat.includes('Физический микрофон')&&caveat.includes('чистая установка')&&caveat.includes('длительная стабильность')&&caveat.includes('не подтверждены')&&caveat.includes('без отправки события'));")
p.write_text(s)
