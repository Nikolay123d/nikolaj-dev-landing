#!/usr/bin/env python3
"""Apply narrowly scoped Windows RC2 release metadata and direct gate fixes after Linux stage."""
from pathlib import Path
import hashlib,json,sys
T=Path(sys.argv[1])/'astra-os';p=T/'data/releases.json';d=json.loads(p.read_text());R=Path(sys.argv[2]);B='https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc2/';SHA='c77f555226ee19f22bbbd1335addd29cfc3015c4bb9fa61f337736cf88338162';SIZE=362138905
# Operate only on confirmed Windows release entries and retain unrelated Linux stage edits.
old=next(x for x in d['releases'] if x['id']=='windows-rc1-111');new=next(x for x in d['releases'] if x['id']=='windows-rc2-111');beta=next(x for x in d['releases'] if x['id']=='windows-beta')
assert beta['current'] and beta['download']['sha256']=='59b80bf449398298ba0035ef27c8c4a25eb7f8f68253e57eb6bbec66f29566d9';assert new['current'] is False and new['status']=='experimental' and new['download']['sha256']==SHA and new['download']['size_bytes']==SIZE and new['download']['url']==B+'AstraOS-1.1.1-rc2-Windows-x64.exe'
checks={x.split()[1]:x.split()[0] for x in (R/'SHA256SUMS.txt').read_text().splitlines() if x.strip()};assert hashlib.sha256((R/'SHA256SUMS.txt').read_bytes()).hexdigest()=='2a89c8496abd2646b221a52886555c2c6065d36213fd253c3d8fe8b38a7582aa'
def asset(n):
 f=R/n
 h=hashlib.sha256()
 with f.open('rb') as q:
  for chunk in iter(lambda:q.read(1024*1024),b''):h.update(chunk)
 assert h.hexdigest()==checks[n]
 return {'url':B+n,'filename':n,'size_bytes':f.stat().st_size,'sha256':checks[n],'sha256_url':B+'SHA256SUMS.txt'}
new['download']['sha256_url']=B+'SHA256SUMS.txt';new['published_at']='2026-12-29T14:29:54Z';new['source']=asset('AstraOS-1.1.1-rc2-Windows-Source.zip');new['extras']=[asset('AstraOS-1.1.1-rc2-Windows-Evidence.zip')]
notes=['Предварительная версия для некоммерческого тестирования: Silero CC BY-NC 4.0, установщик без Authenticode (UNSIGNED). Основная Windows beta и предыдущий RC1 сохранены.','Планировщик сохраняет задачи и напоминания в локальном профиле. Для уведомлений оставьте Астру запущенной.','Отчёт Codex на Windows: 45/45 сценариев на синтетических голосовых записях, 42/42 локальных сценариев в Chrome и столько же в Opera, 25/25 проверок WebView2 и управления программами на тестовых ресурсах. Это не независимый нативный прогон Dot.','Два временных профиля Windows, WebView2 с программной отрисовкой; подтверждены сохранение тестовой заметки, задачи, истории и темпа озвучивания, события проигрывания при заглушённом выводе.','При нагрузке один прогон завис и ещё один не дождался контроллера за 50 секунд. Два последних запуска WebView2: 2,61 и 61,56 секунды.','Физический микрофон, длительная тишина и работа, установленные игры, чистая Windows на другом компьютере и смена DPI между мониторами: NOT TESTED. Linux этим выпуском не обновляется.','Независимо проверены SHA-256 всех 11 файлов и контрольного списка, оба ZIP без повреждений. EXE в Linux не запускался.']
new['notes']=list(dict.fromkeys(notes));new['evidence']=[{'label':'Windows 1.1.1 RC2 на GitHub','url':'https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc2'},{'label':'Отчёт и ограничения','url':B+'CHANGELOG.md'},{'label':'Архив тестов и журналов','url':B+'AstraOS-1.1.1-rc2-Windows-Evidence.zip'},{'label':'Исходный коммит Windows','url':'https://github.com/Nikolay123d/astra-os/tree/44ae834dd5191e5e5ed51f67166631b65cddd86c/windows'}]
old['status']='archived';old['status_label']='RC1 · АРХИВНЫЙ ТЕСТОВЫЙ ВЫПУСК';old['current']=False;note='Предыдущий тестовый RC1: доступен более новый отдельный RC2; исходные ограничения и некоммерческая лицензия Silero остаются в силе.'
if note not in old['notes']:old['notes'].insert(0,note)
p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
p=T/'home-v3.js';s=p.read_text();before='!Number.isSafeInteger(dl.size_bytes)||dl.size_bytes<=0||!/^[a-f0-9]{64}$/i.test(dl.sha256))return;';after='dl.size_bytes!==362138905||dl.sha256!=="'+SHA+'")return;'
if before in s:s=s.replace(before,after,1)
else:assert after in s,'Current direct gate changed; review by hand'
before='size+" · EXE без подписи. Только для некоммерческого тестирования."';after='size+" · EXE без подписи. Silero — только некоммерческое тестирование. Микрофон, чистая установка и длительная стабильность ещё не подтверждены."'
if before in s:s=s.replace(before,after,1)
else:assert after in s
# Keep existing preview panel layout and consent link. Checksums are a direct official link.
p.write_text(s)
p=T/'legal.js';s=p.read_text();before="'Windows '+rc+' — предварительная версия без цифровой подписи для некоммерческого тестирования. Файл загружается напрямую с GitHub без отправки события в счётчик сайта.'";after="'Windows '+rc+' — предварительная версия без цифровой подписи. Silero CC BY-NC 4.0: только некоммерческое тестирование. Физический микрофон, чистая установка и длительная стабильность не подтверждены. Файл загружается напрямую с GitHub без отправки события в счётчик сайта.'"
if before in s:s=s.replace(before,after,1)
else:assert after in s,'Current consent text changed; review by hand'
p.write_text(s)
print('RC2 release metadata/consent hardening complete; preserved other releases, primary Windows beta, same exact direct RC2 route')
