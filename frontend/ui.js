const paths = {
  grid: 'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  cart: 'M2 3h3l3 13h11l3-9H6 M10 20a1 1 0 1 1-2 0 1 1 0 1 1 2 0 M20 20a1 1 0 1 1-2 0 1 1 0 1 1 2 0',
  inbox: 'M3 12v8h18v-8m-18 0h5l2 3h4l2-3h5 M12 2v9m-4-4 4 4 4-4',
  box: 'M12 2 3 7v10l9 5 9-5V7z M3 7l9 5 9-5 M12 12v10 M7.5 4.5l9 5',
  help: 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M9 9a3 3 0 1 1 5 2.24Q12 12.5 12 14 M12 17h.01',
  calendar: 'M5 5h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V7q0-2 2-2 M7 3v4m10-4v4 M3 10h18',
  plus:'M12 4v16M4 12h16', down:'M6 9l6 6 6-6', arrow:'M9 6l6 6-6 6', close:'M6 6l12 12M6 18 18 6',
  profit:'M2 17l7-7 4 4 9-10m-7 0h7v7',
  wallet:'M20 8H5a2 2 0 0 1 0-4h13v4M3 6v12q0 2 2 2h15V8 M21 12h-5v4h5z',
  cost:'M4 4h9l9 9-9 9-9-9z M9 8a1 1 0 1 1-2 0 1 1 0 1 1 2 0',
  bill:'M5 3l3 2 4-2 4 2 3-2v18l-3-2-4 2-4-2-3 2z M9 10h6m-6 4h4',
  percent:'M5 19 19 5 M9 7a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0 M20 17a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0'
};

export const $ = selector => document.querySelector(selector);

export function el(tag, cls='', ...children) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  node.append(...children);
  return node;
}

export function svg(tag, attrs) {
  const node = document.createElementNS('http://www.w3.org/2000/svg',tag);
  for (const [key,value] of Object.entries(attrs)) node.setAttribute(key,value);
  return node;
}

export function icon(name) {
  const image = svg('svg',{viewBox:'0 0 24 24',class:'icon','aria-hidden':true});
  image.append(svg('path',{d:paths[name]}));
  return image;
}

export function button(label, action, cls='') {
  const node = el('button',cls,label);
  node.type = 'button';
  node.onclick = action;
  return node;
}

export const day = iso => iso.split('-').reverse().join('.');
export const number = value => String(value).replace(/\B(?=(\d{3})+(?!\d))/g,'\u00a0');
export function rub(value) {
  const digits = String(Math.abs(value)).padStart(3,'0');
  const cents = digits.slice(-2);
  return (value<0?'−':'') + number(digits.slice(0,-2)) +
    (cents==='00'?'':','+cents) + '\u00a0₽';
}
export const percent = value => value===null ? '—' : value.replace('.',',')+'%';
export const sign = value => value<0?'negative':value>0?'positive':'';
export const profit = value => el('strong',sign(value),rub(value));
export const empty = text => el('p','empty',text);
export const categories = {commission:'Комиссия',logistics:'Логистика',ads:'Реклама'};
export const metrics = {revenue_kop:'Выручка',cogs_kop:'Себестоимость',expenses_kop:'Расходы',profit_kop:'Прибыль'};

export function table(labels, rows, action, left=1) {
  if (!rows.length) return empty('За выбранный период нет операций.');
  const head = el('tr'), body = el('tbody');
  labels.forEach((label,i)=>head.append(el('th',i<left?'left':'',label)));
  rows.forEach((values,i)=>{
    const row = el('tr');
    values.forEach((item,j)=>{
      const cell = el('td',j<left?'left':'',item);
      cell.dataset.label=labels[j];
      if (j===0 && action) {
        const open = button(item,()=>action(i),'row-action');
        cell.replaceChildren(open);
        row.onclick = e=>{ if (!open.contains(e.target)) open.click(); };
        row.className = 'clickable';
      }
      row.append(cell);
    });
    body.append(row);
  });
  return el('div','scroll',el('table','',el('thead','',head),body));
}
