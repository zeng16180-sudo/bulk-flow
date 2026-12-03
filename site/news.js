(() => {
  'use strict';

  const page = document.getElementById('news');
  if (!page) return;

  const data = window.FLOW_NEWS;
  const auto = window.FLOW_NEWS_AUTO;
  const list = page.querySelector('#news-list');
  const filters = page.querySelector('#news-filters');
  const count = page.querySelector('#news-count');
  const categories = {
    freight: '運價與運力',
    iron: '鐵礦砂與鋼鐵',
    grain: '穀物與油籽',
    companies: '台灣航商',
  };
  const byURL = new Map();
  for (const item of [...(auto?.items || []), ...(data?.items || [])]) {
    byURL.set(item.url, item);
  }
  const items = [...byURL.values()]
    .sort((a, b) => b.published.localeCompare(a.published))
    .slice(0, 36);
  const formatDate = value => value.replaceAll('-', '/');

  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function article(item) {
    const node = element('article', '', 'news-item');
    const meta = element('div', '', 'news-meta');
    const date = element('time', formatDate(item.published));
    date.dateTime = item.published;
    meta.append(date, element('span', categories[item.category]), element('span', item.source));

    const body = element('div');
    body.append(element('h3', item.title));
    if (item.summary) body.append(element('p', item.summary, 'news-summary'));
    if (item.watch) {
      const note = element('p', '', 'news-observation');
      note.append(element('strong', '後續觀察'), '　' + item.watch);
      body.append(note);
    }
    const link = element('a', '查看原文');
    link.href = item.url;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    link.setAttribute('aria-label', '查看原文 ' + item.title);
    body.append(link);
    node.append(meta, body);
    return node;
  }

  function render(category) {
    const selected = category === 'all' ? items : items.filter(item => item.category === category);
    filters.querySelectorAll('button').forEach(button => {
      button.setAttribute('aria-pressed', String(button.dataset.category === category));
    });
    count.textContent = selected.length + ' 則';
    list.replaceChildren(...(selected.length
      ? selected.map(article)
      : [element('p', '這個分類暫無已整理的新聞。', 'news-empty')]));
  }

  const period = page.querySelector('#news-period');
  if (items.length) {
    const first = items.at(-1).published;
    const latest = items[0].published;
    const span = first === latest ? formatDate(first) : formatDate(first) + '–' + formatDate(latest);
    const checked = auto?.checked;
    period.textContent = span + ' 發布' + (checked
      ? ' · ' + formatDate(checked) + ' 自動查核'
      : data?.checked ? ' · ' + formatDate(data.checked) + ' 整理' : '');
  }

  for (const [key, label] of [['all', '全部'], ...Object.entries(categories)]) {
    const button = element('button', label);
    button.type = 'button';
    button.dataset.category = key;
    button.addEventListener('click', () => render(key));
    filters.append(button);
  }
  render('all');
})();
