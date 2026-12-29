"use strict";
function selectTabs(id, action) {
  const tabs = Array.from(document.querySelectorAll('#' + id + ' button'));
  for (const [index, button] of tabs.entries()) {
    button.addEventListener('click', () => {
      for (const tab of tabs) tab.setAttribute('aria-pressed', String(tab === button));
      action(button, index);
    });
  }
}
selectTabs('preview', button => {
  const shot = document.querySelector('#shot');
  const data = button.dataset;
  shot.width = Number(data.width);
  shot.height = Number(data.height);
  shot.alt = data.label;
  document.querySelector('#zoom').href = data.page;
  document.querySelector('#enlarge').href = data.page;
  document.querySelector('#screenLabel').textContent = data.label;
  document.querySelector('#caption').textContent = data.caption;
  shot.src = data.page;
});
selectTabs('os', (_, index) => {
  const win = document.querySelector('#windows');
  const linux = document.querySelector('#ubuntu');
  const link = document.querySelector('#help .setup-image');
  const img = link.querySelector('img');
  win.hidden = index !== 0;
  linux.hidden = index === 0;
  img.alt = 'Первый запуск в ' + (index === 0 ? 'Windows' : 'Ubuntu');
  link.href = img.src = (index === 0 ? win : linux).dataset.image;
});
document.querySelector('#instructions').onclick = () => document.querySelector('#os button:last-child').click();
