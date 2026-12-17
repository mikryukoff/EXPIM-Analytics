import {$,el,icon,button,day,number,rub,percent,sign,profit,empty,table,categories,metrics} from './ui.js';
import {comparison,structure} from './charts.js';

const content=$('#content'), dates=$('#dates'), entry=$('#entry'), form=$('#entry form');
const field=form.elements, dialog=$('#details');
let data, period={}, filter={}, revision=0, saving=false, timer, pending;
const section=()=>['sales','receipts','stock'].includes(location.hash.slice(1)) ? location.hash.slice(1) : 'overview';
const name=id=>data.products.find(p=>p.id===id).name;
const units=q=>number(q)+' шт.';
const line=(label,value)=>el('div','line',el('span','',label),el('b','',value));
const formula=(r,amount)=>units(r.qty)+' × '+rub(r.price_kop)+' = '+rub(amount);
const market=m=>el('span','badge '+(m==='Ozon'?'ozon':'wb'),m);
const product=p=>el('span','product',el('span','cube c'+p.id,icon('box')),p.name);

document.querySelectorAll('[data-icon]').forEach(n=>n.prepend(icon(n.dataset.icon)));
$('#period').append(icon('down'));
document.querySelectorAll('dialog').forEach(d=>{
  const close=button(icon('close'),()=>d.close(),'close');
  close.setAttribute('aria-label','Закрыть');
  d.prepend(close);
  d.addEventListener('cancel',event=>{if(saving) event.preventDefault();});
});

function show(title,...children) {
  const h=el('h2','',title);
  h.id='title';
  $('#body').replaceChildren(h,...children);
  if (!dialog.open) dialog.showModal();
  dialog.scrollTop=0;
}

$('#help').onclick=()=>show('Как считаем',
  el('h3','','Прибыль и маржинальность'),
  el('p','','Из выручки вычитаем себестоимость и расходы на продажу. Маржинальность — доля прибыли в выручке. Если выручки нет, показываем прочерк.'),
  el('h3','','Себестоимость по FIFO'),
  el('p','','У обеих площадок один склад. Сначала списываем самые ранние партии товара. В один день поступления учитываются раньше продаж.'),
  el('h3','','Остатки'),
  el('p','','Учитываем всю историю до конца выбранного периода. Каждую оставшуюся единицу оцениваем по закупочной цене её партии.'));

function saleDetails(s) {
  show('Продажа №'+s.id,
    el('div','intro',name(s.product_id),market(s.marketplace),day(s.date)),
    el('h3','','Выручка'),el('p','math',formula(s,s.revenue_kop)),
    el('h3','','Себестоимость по FIFO'),
    ...s.allocations.map(a=>el('div','allocation',el('small','','Партия №'+a.receipt_id+' от '+day(a.date)),formula(a,a.cost_kop))),
    line('Итого по партиям',rub(s.cogs_kop)),el('h3','','Расходы'),
    ...Object.entries(categories).map(([key,label])=>line(label,rub(s[key]))),
    line('Итого расходов',rub(s.expenses_kop)),
    el('div','result',el('h3','','Прибыль'),
      el('div','math',rub(s.revenue_kop)+' − '+rub(s.cogs_kop)+' − '+rub(s.expenses_kop)+' = ',profit(s.profit_kop)),
      line('Маржинальность',percent(s.margin))));
}
function receiptDetails(r) {
  show('Поступление №'+r.id,el('div','intro',name(r.product_id),day(r.date)),
    el('h3','','Закупка'),el('p','math',formula(r,r.cost_kop)),
    line('Остаток на конец периода',units(r.remaining)),
    line('Стоимость остатка',rub(r.stock_kop)));
}

function go(key,params={}) {
  filter=params;
  if (section()===key) render();
  else location.hash=key;
}

function cards() {
  const t=data.totals;
  const items=[
    ['Прибыль',profit(t.profit_kop),'profit'],
    ['Выручка',rub(t.revenue_kop),'wallet'],
    ['Себестоимость',rub(t.cogs_kop),'cost'],
    ['Расходы',rub(t.expenses_kop),'bill'],
    ['Маржинальность',percent(t.margin),'percent'],
    ['Стоимость остатков',rub(t.stock_kop),'box']
  ];
  return el('div','cards',...items.map(([label,value,key])=>{
    const card=button(el('span','card-label',icon(key),label),
        ()=>go(key==='box'?'stock':'sales'),'panel card '+key);
    const amount=el('span','amount',value);
    if (key==='box') amount.append(el('small','',units(t.stock_qty)));
    card.append(amount);
    return card;
  }));
}
const figures=r=>[rub(r.revenue_kop),rub(r.cogs_kop),rub(r.expenses_kop),profit(r.profit_kop),percent(r.margin)];
const labels=[...Object.values(metrics),'Маржинальность'];

function productsTable() {
  const rows=data.products;
  return table(['Товар',...labels,'Остаток','Стоимость остатка'],
    rows.map(p=>[product(p),...figures(p),units(p.stock_qty),rub(p.stock_kop)]),
    i=>go('sales',{product:rows[i].id}));
}

function operations() {
  const rows=[...data.receipts,...data.sales].sort((a,b)=>
    b.date.localeCompare(a.date)||Number(!!b.marketplace)-Number(!!a.marketplace)||b.id-a.id).slice(0,5);
  return table(['Дата','Операция','Товар','Маркетплейс','Количество','Сумма','Прибыль',''],
    rows.map(r=>[day(r.date),el('span','kind',icon(r.marketplace?'cart':'inbox'),r.marketplace?'Продажа':'Поступление'),
      name(r.product_id),r.marketplace?market(r.marketplace):'—',units(r.qty),
      rub(r.revenue_kop??r.cost_kop),r.marketplace?profit(r.profit_kop):'—',icon('arrow')]),
    i=>rows[i].marketplace?saleDetails(rows[i]):receiptDetails(rows[i]),4);
}

function panel(title,child,extra='') {
  return el('section','panel',el('div','panel-top',el('h2','',title),extra),child);
}

function salesTable() {
  const rows=data.sales.filter(s=>(!filter.market||filter.market===s.marketplace) &&
    (!filter.product||filter.product===s.product_id) && (!filter.category||s[filter.category])).reverse();
  return table(['Дата','Товар','Маркетплейс','Кол-во','Цена',...labels,''],
    rows.map(s=>[day(s.date),name(s.product_id),market(s.marketplace),number(s.qty),
      rub(s.price_kop),...figures(s),icon('arrow')]),i=>saleDetails(rows[i]),3);
}

function stockTable(receipts) {
  const rows=receipts?[...data.receipts].reverse():data.stock.filter(r=>r.remaining);
  if (!rows.length && !receipts) return empty('На конец периода на складе нет товаров.');
  return table(['Дата партии','Товар','Закупочная цена','Поступило','Сумма','Остаток','Стоимость остатка',''],
    rows.map(r=>[day(r.date),name(r.product_id),rub(r.price_kop),units(r.qty),
      rub(r.cost_kop),units(r.remaining),rub(r.stock_kop),icon('arrow')]),i=>receiptDetails(rows[i]),2);
}

function render() {
  const key=section();
  for (const link of document.querySelectorAll('nav a')) {
    if (link.hash==='#'+key) {
      link.setAttribute('aria-current','page');
      $('h1').textContent=link.textContent;
    } else link.removeAttribute('aria-current');
  }
  if (!data) return;
  content.replaceChildren();
  if (key==='overview') {
    content.append(cards());
    if (!data.sales.length && !data.receipts.length) content.append(empty('За этот период операций нет. Выберите другие даты.'));
    content.append(el('div','charts',comparison(data,m=>go('sales',{market:m.marketplace})),
      structure(data,key=>go('sales',{category:key}))),
      panel('Прибыльность товаров',productsTable()),
      panel('Последние операции',operations()));
  } else if (key==='sales') {
    const label=filter.market||categories[filter.category]||(filter.product&&name(filter.product));
    const tag=label?button(label+' ×',()=>go('sales'),'tag'):'';
    content.append(panel('Продажи за период',salesTable(),tag));
    if (!label) content.append(panel('По маркетплейсам',table(['Площадка',...labels],
      data.markets.map(m=>[market(m.marketplace),...figures(m)]),
      i=>go('sales',{market:data.markets[i].marketplace}))));
  } else if (key==='receipts') {
    content.append(panel('Поступления за период',stockTable(true)));
  } else {
    content.append(panel('На конец периода',table(['Товар','Остаток','Стоимость остатка'],
      data.products.map(p=>[product(p),units(p.stock_qty),rub(p.stock_kop)])),
      el('b','',units(data.totals.stock_qty)+' · '+rub(data.totals.stock_kop))),
      panel('Остатки по партиям',stockTable(false)));
  }
}
window.onhashchange=()=>{render();window.scrollTo(0,0);};
document.querySelectorAll('nav a,.brand').forEach(a=>a.onclick=()=>{filter={};render();});

async function request(url,options) {
  let response;
  try { response=await fetch(url,options); }
  catch { throw new Error('Нет связи с сервером. Повторите запрос.'); }
  const result=await response.json().catch(()=>null);
  if (!response.ok || !result) throw new Error(result?.message||'Не удалось получить ответ. Повторите запрос.');
  return result;
}

async function load() {
  const current=++revision;
  data=null;
  $('#add').disabled=true;
  content.replaceChildren(empty('Загружаем данные…'));
  try {
    const result=await request('/api/dashboard?'+new URLSearchParams(period));
    if (current!==revision) return;
    data=result;
    render();
    $('#add').disabled=false;
  } catch (err) {
    if (current===revision) content.replaceChildren(el('div','empty',err.message,button('Повторить',load)));
  }
}

$('#period').onclick=()=>dates.showModal();
const range=$('#dates form').elements;
function applyPeriod(start,end) {
  period={};
  if (start) period.start=start;
  if (end) period.end=end;
  $('#period span').textContent=start&&end?day(start)+' – '+day(end):
    start?'С '+day(start):end?'По '+day(end):'Весь период';
  dates.close();
  load();
}
dates.onclose=()=>{
  range.start.value=period.start||'';
  range.end.value=period.end||'';
  range.end.setCustomValidity('');
};
range.end.oninput=range.start.oninput=()=>range.end.setCustomValidity('');
$('#dates form').onsubmit=e=>{
  e.preventDefault();
  if (range.end.value && range.start.value>range.end.value) {
    range.end.setCustomValidity('Конец периода раньше начала.');
    range.end.reportValidity();
  } else applyPeriod(range.start.value,range.end.value);
};
$('#all').onclick=()=>applyPeriod('','');

function updateForm() {
  const sale=field.kind.value==='sale';
  document.querySelectorAll('#entry .sale').forEach(n=>n.hidden=!sale);
  field.marketplace.disabled=!sale;
  $('#entry fieldset').disabled=!sale;
  $('#price-label').textContent=sale?'Цена продажи, ₽/шт.':'Цена закупки, ₽/шт.';
  const mp=field.marketplace.value;
  field.marketplace.replaceChildren(...data.listings.filter(l=>l.product_id===Number(field.product_id.value))
    .map(l=>new Option(l.marketplace,l.marketplace,false,l.marketplace===mp)));
  $('#failure').textContent='';
}
$('#add').onclick=()=>{
  form.reset();
  field.product_id.replaceChildren(...data.products.map(p=>new Option(p.name,p.id)));
  field.kind.value=['receipts','stock'].includes(section())?'receipt':'sale';
  field.date.value=new Intl.DateTimeFormat('sv-SE').format(new Date());
  updateForm();
  entry.showModal();
};
$('#cancel').onclick=()=>entry.close();
form.onchange=e=>{if (['kind','product_id'].includes(e.target.name)) updateForm();};

function kopecks(input) {
  const value=input.value.trim().replace(',','.');
  if (!/^\d{1,7}(\.\d{1,2})?$/.test(value)) throw new Error('Введите сумму в рублях, например 1250,50.');
  const [whole,cents='']=value.split('.');
  const amount=Number(whole+cents.padEnd(2,'0'));
  if (amount>100000000) throw new Error('Укажите сумму до 1 000 000 ₽.');
  return amount;
}
function notify(message) {
  clearTimeout(timer);
  $('#notice').textContent=message;
  $('#notice').hidden=false;
  timer=setTimeout(()=>$('#notice').hidden=true,6000);
}

form.onsubmit=async event=>{
  event.preventDefault();
  if (saving) return;
  const submit=$('#entry [type=submit]');
  try {
    const op={kind:field.kind.value,date:field.date.value,product_id:Number(field.product_id.value),
      qty:Number(field.qty.value),price_kop:kopecks(field.price_kop)};
    if (op.kind==='sale') {
      op.marketplace=field.marketplace.value;
      for (const key of Object.keys(categories)) op[key]=kopecks(field[key]);
    }
    const signature=JSON.stringify(op);
    if (pending?.signature!==signature) pending={signature,id:crypto.randomUUID()};
    saving=true;
    $('#failure').textContent='';
    entry.querySelectorAll('button,input,select').forEach(n=>n.disabled=true);
    submit.textContent='Сохраняем…';
    await request('/api/operations',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({...op,external_id:pending.id})});
    pending=null;
    entry.close();
    const outside=op.date<period.start||op.date>period.end;
    notify('Операция сохранена.'+(outside?' Дата операции вне выбранного периода.':''));
    filter={};
    await load();
  } catch (err) {
    $('#failure').textContent=err.message;
  } finally {
    saving=false;
    entry.querySelectorAll('button,input,select').forEach(n=>n.disabled=false);
    field.marketplace.disabled=field.kind.value!=='sale';
    submit.textContent='Сохранить';
  }
};

render();
load();
