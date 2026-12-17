import {button,categories,el,empty,metrics,rub,svg} from './ui.js';

function compact(kop) {
  if (Math.abs(kop)<10000000) return rub(kop).slice(0,-2);
  return new Intl.NumberFormat('ru-RU',{notation:'compact',maximumFractionDigits:1}).format(kop/100);
}

function horizontal(markets,width,min,max) {
  const chart=svg('svg',{width:'100%',height:256,viewBox:`0 0 ${width} 256`});
  const x=value=>2+(value-min)/(max-min)*(width-92);
  Object.entries(metrics).forEach(([key,label],index)=>{
    const y=index*65+14;
    const caption=svg('text',{x:2,y});
    caption.textContent=label;
    chart.append(caption);
    markets.forEach((market,i)=>{
      const value=market[key], row=y+7+i*16;
      const amount=svg('text',{x:width-2,y:row+10,'text-anchor':'end',class:'bar-label'});
      amount.textContent=compact(value);
      chart.append(svg('rect',{x:Math.min(x(value),x(0)),y:row,rx:3,
        width:Math.abs(x(value)-x(0)),height:11,class:'series'+i}),amount);
    });
  });
  return chart;
}

function bars(markets,width) {
  const keys = Object.keys(metrics);
  const values = markets.flatMap(m=>keys.map(k=>m[k]));
  const max = Math.max(0,...values), min = Math.min(0,...values);
  if(width<460 || values.some(v=>compact(v).length*7 > (width-65)/8-6))
    return horizontal(markets,width,min,max);
  const raw = (max-min)/4;
  const base = 10**Math.floor(Math.log10(raw));
  const step = Math.max(1,[1,1.5,2,2.5,3,4,5,6,8,10].find(v=>v*base>=raw)*base);
  const top = Math.ceil(max/step)*step, bottom = Math.floor(min/step)*step;
  const height = 215, left = Math.max(48,compact(top).length*7+12,compact(bottom).length*7+12);
  const group = (width-left)/4, bar = Math.min(38,group*.29);
  const y = v=>20+(top-v)/(top-bottom)*(height-68);
  const chart = svg('svg',{width:'100%',height,viewBox:`0 0 ${width} ${height}`,role:'img',
    'aria-label':markets.map(m=>m.marketplace+' '+keys.map(k=>metrics[k]+' '+rub(m[k])).join(', ')).join('. ')});
  function label(text,x,y,cls='') {
    const t = svg('text',{x,y,class:cls,'text-anchor':cls==='axis'?'end':'middle'});
    t.textContent=text;
    chart.append(t);
  }
  for(let tick=bottom;tick<=top;tick+=step) {
    chart.append(svg('line',{x1:left,x2:width,y1:y(tick),y2:y(tick),class:tick?'grid':'zero'}));
    if (left) label(compact(tick),left-10,y(tick)+4,'axis');
  }
  keys.forEach((key,i)=>{
    const center=left+(i+.5)*group;
    label(metrics[key],center,height-5,'caption');
    markets.forEach((m,j)=>{
      const value=m[key], x=center+(j?3:-bar-3);
      const rect=svg('rect',{x,y:Math.min(y(value),y(0)),width:bar,
        height:Math.abs(y(0)-y(value)),rx:4,class:'series'+j});
      const title=svg('title',{});
      title.textContent=m.marketplace+' · '+rub(value);
      rect.append(title);
      chart.append(rect);
      label(compact(value),x+bar/2,y(value)+(value<0?15:-8),'bar-label');
    });
  });
  return chart;
}

export function comparison(data,open) {
  const legend=el('div','legend');
  data.markets.forEach((m,i)=>{
    const b=button(m.marketplace,()=>open(m),'key');
    b.prepend(el('i','dot series'+i));
    legend.append(b);
  });
  const plot=el('div','plot');
  if (data.sales.length && data.markets.some(m=>Object.keys(metrics).some(k=>m[k]))) {
    const observer=new ResizeObserver(([entry])=>{
      const width=Math.floor(entry.contentRect.width);
      if (width) plot.replaceChildren(bars(data.markets,width));
    });
    observer.observe(plot);
  } else plot.append(empty('Нет оборотов за выбранный период.'));
  return el('section','panel comparison',el('div','panel-top',el('h2','','Маркетплейсы, ₽'),legend),plot);
}

export function structure(data,open) {
  const total=data.totals.expenses_kop;
  const panel=el('section','panel structure',el('div','panel-top',el('h2','','Структура расходов')));
  if (!total) {
    panel.append(empty('За выбранный период расходов нет.'));
    return panel;
  }
  const ring=svg('svg',{viewBox:'0 0 120 120','aria-hidden':true});
  const legend=el('div','breakdown');
  let start=0;
  Object.entries(categories).forEach(([key,label],i)=>{
    const value=data.expenses[key], arc=value/total*100;
    if (arc) ring.append(svg('circle',{cx:60,cy:60,r:51,fill:'none','stroke-width':14,
      pathLength:100,transform:'rotate(-90 60 60)','stroke-dasharray':Math.max(arc-.5,arc*.94)+' 100',
      'stroke-dashoffset':-start,class:'part'+i}));
    start+=arc;
    const row=button(el('span','key',el('i','dot part'+i),label),()=>open(key),'expense');
    row.append(el('b','',rub(value)));
    legend.append(row);
  });
  const center=el('div','center',el('small','','Итого'),el('strong','',rub(total)));
  panel.append(el('div','donut-area',el('div','ring',ring,center),legend));
  return panel;
}
