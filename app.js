'use strict';
const live = bundle.live || bundle.archive;
const pins = [...document.querySelectorAll('[data-case]')];
const pinnedDates = pins.map(a => a.dataset.case);
const site = 'https://silang486.github.io/pool-ledger/';
const get = id => document.getElementById(id);
const text = (id, value) => { get(id).textContent = value; };
const dayKey = (r, i) => r.dates[i].slice(0, 10);
const compact = new Intl.NumberFormat('en-US', {notation:'compact', maximumFractionDigits:2});
const preciseCompact = new Intl.NumberFormat('en-US', {notation:'compact', minimumFractionDigits:2, maximumFractionDigits:2});
const decimals = new Intl.NumberFormat('en-US', {minimumFractionDigits:2, maximumFractionDigits:2});
const integer = new Intl.NumberFormat('en-US', {maximumFractionDigits:0});
function amount(value, unit, format=compact, signed=true) {
  if (unit === 'USD' && format === compact && Math.abs(value) >= 1e6) format = preciseCompact;
  const sign = value < 0 ? '−' : value > 0 && signed ? '+' : '';
  return sign + (unit === 'USD' ? '$' : '') + format.format(Math.abs(value)) + (unit === 'SOL' ? ' SOL' : '');
}
const venues = {manifest:'Manifest', byreal:'Byreal', orca:'Orca', 'raydium-clmm':'Raydium CLMM', meteora:'Meteora', humidifi:'HumidiFi', hadron:'Hadron', 'pancakeswap-v3-solana':'PancakeSwap V3', zerofi:'ZeroFi'};
const venueName = dex => venues[dex] || dex.split('-').map(w=>w.charAt(0).toUpperCase()+w.slice(1)).join(' ');
const poolTitle = p => venueName(p.dex)+' '+p.name.replace(/\s*\/\s*/g,'/');
const label = p => `${p.name} on ${venueName(p.dex)}`;
const diff = (p, i, u) => p[u][i] - p[u][i-1];
const sum = values => values.reduce((a,b) => a+b, 0);
function compare(rows, i, unit) {
  const sorted = [...rows].sort((a,b) => Math.abs(diff(b,i,unit))-Math.abs(diff(a,i,unit)));
  const net = sum(rows.map(p => diff(p,i,unit)));
  return {net, sorted, prior:sum(rows.map(p=>p[unit][i-1])), latest:sum(rows.map(p=>p[unit][i])),
    up:rows.filter(p=>diff(p,i,unit)>0).length, flips:sorted.filter(p => net*(net-diff(p,i,unit))<0)};
}
function view(hash) {
  const q = new URLSearchParams(hash.slice(1));
  const day = q.get('day'), unit = q.get('unit') === 'SOL' ? 'SOL' : 'USD';
  const filter = q.get('filter') === 'nonstable' ? 'nonstable' : 'all';
  const archive = q.get('edition') === 'archive' || (pinnedDates.includes(day) && q.get('edition') !== 'live');
  const report = archive ? bundle.archive : live;
  const rows = report.rows.filter(p => filter === 'all' || !p.stable);
  const days = report.dates.slice(1).map((_, n) => compare(rows,n+1,unit));
  const best = days.reduce((idx,d,i) => d.flips.length && (idx<0 || Math.abs(d.net)>Math.abs(days[idx].net)) ? i : idx, -1);
  const found = report.dates.findIndex((_,i) => i>0 && dayKey(report,i)===day);
  const i = found>0 ? found : best<0 ? days.length : best+1;
  const omitted = rows.length>1 && rows.find(p=>p.address===q.get('omit')) || null;
  const active = rows.filter(p=>p!==omitted);
  const checks = filter==='all' ? report.checks : report.nonstableChecks;
  const units = Object.fromEntries(['USD','SOL'].map(u=>[u,compare(active,i,u)]));
  return {report,archive,unit,filter,i,rows,days,omitted,active,units,checks,day:dayKey(report,i),
    base:days[i-1],current:units[unit],cross:checks[i-1],missing:day && found<0 ? day : null};
}
function shareHash(v) {
  const matchesArchive = v.report === bundle.archive && pinnedDates.includes(v.day);
  return hashOf(v, {archive: v.archive || matchesArchive});
}
function hashOf(v, patch={}) {
  const s = {...v,...patch};
  const q = new URLSearchParams({day:s.day,unit:s.unit});
  q.set('edition',s.archive ? 'archive' : 'live');
  if(s.filter==='nonstable') q.set('filter',s.filter);
  if(s.omitted) q.set('omit',s.omitted.address);
  return '#'+q.toString();
}
let state;
function change(patch) {const next=hashOf(state,patch); if(location.hash!==next) location.hash=next;}
const flipUnits = v => v.units.USD.net * v.units.SOL.net < 0;
function narrative(v) {
  const {base,current,active,unit,units,day,report,i,omitted,cross}=v;
  const pinned = report===bundle.archive && pinnedDates.includes(day);
  const usd = n=>amount(n,'USD');
  const pair = p=>`${label(p)} moved ${amount(diff(p,i,unit),unit)}.`;
  if(!active.length) return ['No matched pools in this category.', 'Choose All matched pools to see this window.'];
  if(omitted) return [`Without ${omitted.name}, the change is ${amount(current.net,unit)}.`, `${label(omitted)} is excluded. The same ${v.rows.length} pools together moved ${amount(base.net,unit)}.`];
  if(pinned && day===pinnedDates[1]) return ['USD turnover fell. In SOL terms, it rose.', `Across ${active.length} pools, the same swaps moved ${usd(units.USD.net)} in dollar terms and ${amount(units.SOL.net,'SOL',integer)} at hourly SOL prices.`];
  if(pinned && day===pinnedDates[2]) {
    if(v.filter==='all') return ['Two more pools erase the USD reversal.', `Adding two newer pools removes the USD reversal. The SOL-equivalent change still reverses.`];
    return ['With stablecoin pairs out, the USD reversal disappears.', `The ${active.length}-pool USD change is ${usd(units.USD.net)}. With the two newer pools it is ${usd(cross.USD.net)}. No single removal flips either USD result.`];
  }
  const majority = current.up > active.length/2 && current.net<0;
  const headline = majority ? `${current.up} of ${active.length} pools rose. Total volume fell ${amount(-current.net,unit,compact,false)}.` : `${active.length} pools, ${amount(current.net,unit)} in daily turnover.`;
  const driver=current.flips[0] || current.sorted[0];
  return [headline, `${pair(driver)} The other ${active.length-1} pools together moved ${amount(current.net-diff(driver,i,unit),unit)}.`];
}
function drawChart(v) {
  const {days,checks,report,unit}=v;
  const flipCount=days.filter(d=>d.flips.length).length;
  text('explore',`Explore all ${days.length} days`);
  text('historySummary',`One pool can reverse ${flipCount} of ${days.length} ${unit} headlines.`);
  const max=Math.max(1,...days.map(d=>Math.abs(d.net)));
  const magnitude=10**Math.floor(Math.log10(max));
  const bound=Math.ceil(max/magnitude)*magnitude;
  text('hi',amount(bound,unit).replace(' SOL',''));text('lo',amount(-bound,unit).replace(' SOL',''));
  const chart=get('timeline'),tip=get('chartTip'); chart.replaceChildren();tip.hidden=true;
  days.forEach((d,j)=>{
    const day=dayKey(report,j+1), b=document.createElement('button');b.className='day';
    const desc=`${day} · ${amount(d.net,unit,decimals)} · ${d.flips.length?'one-pool reversal':'no one-pool reversal'}`;
    b.setAttribute('aria-label',desc);b.setAttribute('aria-pressed',String(v.i===j+1));
    const bar=document.createElement('i'); if(d.net<0) bar.className='negative';
    bar.style.height=d.net===0?'0':`max(2px, ${Math.abs(d.net)/bound*50}%)`;
    if(d.net<0) bar.style.top='50%';else bar.style.bottom='50%'; b.append(bar);
    if(d.flips.length){const diamond=document.createElement('b');diamond.textContent='◆';b.append(diamond);}
    const show=()=>{tip.textContent=desc;tip.hidden=false;b.setAttribute('aria-describedby','chartTip');};
    const hide=()=>{tip.hidden=true;b.removeAttribute('aria-describedby');};
    b.onmouseenter=b.onfocus=show;b.onmouseleave=()=>{if(document.activeElement!==b)hide();};b.onblur=hide;
    b.onclick=()=>change({day,omitted:null});chart.append(b);
  });
  text('firstDate',dayKey(report,1));text('lastDate',dayKey(report,days.length));
}
function drawPools(v) {
  const {current,i,unit}=v;const bars=get('bars'),table=get('all');bars.replaceChildren();table.replaceChildren();
  const max=Math.max(1,...current.sorted.map(p=>Math.abs(diff(p,i,unit))));
  current.sorted.forEach((p,j)=>{
    const move=diff(p,i,unit), a=document.createElement('a');a.href='https://www.geckoterminal.com/solana/pools/'+encodeURIComponent(p.address);a.textContent=p.name;
    if(j<5){
      const row=document.createElement('div');row.className='row';const name=document.createElement('div'),venue=document.createElement('small');
      venue.textContent=venueName(p.dex);name.append(a.cloneNode(true),venue);
      const track=document.createElement('div'),fill=document.createElement('i');track.className='bar';const width=50*Math.abs(move)/max;
      fill.style.width=width+'%';fill.style.left=(move<0?50-width:50)+'%';fill.style.background=move<0?'var(--down)':'var(--up)';track.append(fill);
      const value=document.createElement('b');value.textContent=amount(move,unit);row.append(name,track,value);bars.append(row);
    }
    const tr=table.insertRow();tr.insertCell().append(a,' / '+venueName(p.dex)+' / '+p.address.slice(0,6));
    for(const v of [amount(p[unit][i-1],unit,compact,false),amount(p[unit][i],unit,compact,false),amount(move,unit)])tr.insertCell().textContent=v;
  });
}
function drawProof(v) {
  const {rows, active, current, base, cross, unit, omitted, i} = v;
  const counter = v.report === bundle.archive && v.day === pinnedDates[2] && unit === 'USD';
  const crossUnit = !counter && (flipUnits(v) || (v.report === bundle.archive && v.day === pinnedDates[1]));
  const driver = omitted || base.flips[0];
  const button = get('tryOmit');
  const period = !counter && !crossUnit && !driver;
  const canAct = crossUnit || !!driver;
  get('proofGrid').className = 'proofgrid' + (period ? ' period' : canAct ? '' : ' two');
  get('center').hidden = !canAct && !period;
  get('middleMetric').hidden = !period;
  button.hidden = !canAct;
  function side(id, caption, n, u, note, selected, format=compact, signed=true) {
    text(id+'Label',caption);
    text(id+'Value',amount(n,u,format,signed));
    text(id+'Note',note);
    get(id+'Value').className = 'metric ' + (!signed || n===0 ? '' : n<0?'down':'up');
    get(id+'Side').classList.toggle('active',selected);
  }
  if (crossUnit) {
    side('left','USD reported',v.units.USD.net,'USD',`${active.length} pools · 24h change`,unit==='USD',preciseCompact);
    side('right','CoinGecko hourly SOL/USD',v.units.SOL.net,'SOL','Same swaps in SOL equivalent',unit==='SOL',integer);
    button.textContent = unit==='USD'?'View in SOL →':'View in USD ←';
    button.onclick = () => change({unit:unit==='USD'?'SOL':'USD'});
    return;
  }
  if (period) {
    side('left','Previous 24h',current.prior,unit,'',false,compact,false);
    text('middleValue',amount(current.latest,unit,compact,false));
    side('right','24h change',current.net,unit,`${active.length} matched pools`,true);
    return;
  }
  const falling = rows.filter(p=>diff(p,i,unit)<0).length;
  if (counter) {
    const after = driver ? base.net-diff(driver,i,unit) : base.net;
    const note = driver ? (omitted ? `All ${rows.length} pools: ${amount(base.net,unit)}` : `Without ${poolTitle(driver)}: ${amount(after,unit)}`) : 'No single-pool USD reversal';
    side('left',`${rows.length}-pool sample${omitted?' · one removed':''}`,current.net,unit,note,true);
    side('right',`${cross.count}-pool sample`,cross.USD.net,'USD',cross.USD.reversal?'Single-pool USD reversal':'No single-pool USD reversal',false);
  } else {
    const after = base.net-diff(driver,i,unit);
    side('left',`All ${rows.length} pools · 24h change`,base.net,unit,`${base.up} rising · ${falling} falling`,!omitted);
    side('right','Without '+poolTitle(driver),after,unit,base.net*after<0?`Headline flips ${after>0?'positive':'negative'}`:`${rows.length-1} pools remaining`,!!omitted);
  }
  if (driver) {
    button.textContent = omitted ? `Restore all ${rows.length} pools ←` : `Remove ${poolTitle(driver)} →`;
    button.onclick = () => change({omitted:omitted?null:driver});
  }
}
function render() {
  const v=state=view(location.hash), {report,rows,current,base,cross,unit,filter,omitted,i}=v;
  const [title,deck]=narrative(v);text('headline',title);text('deck',deck);
  text('asof',`Rolling ${live.dates.length-1}d`);
  text('edition',v.archive?`Pinned archive · ${report.end}`:`Rolling window · snapshot ${live.end}`);get('backLive').hidden=!v.archive;text('viewing',`Viewing ${v.day}`);get('viewing').hidden=report===bundle.archive && pinnedDates.includes(v.day);
  get('routeNote').hidden=!v.missing;text('routeNote',v.missing?`${v.missing} is outside this edition. Showing ${v.day}.`:'');
  for(const a of pins) {
    a.href=hashOf(v,{archive:true,day:a.dataset.case,unit:'USD',omitted:null});
    a.setAttribute('aria-current',String(report===bundle.archive && v.day===a.dataset.case));
  }
  for(const b of document.querySelectorAll('[data-filter]'))b.setAttribute('aria-pressed',String(filter===b.dataset.filter));
  for(const b of document.querySelectorAll('[data-unit]'))b.setAttribute('aria-pressed',String(unit===b.dataset.unit));
  drawProof(v);
  const other=report.rows.filter(p=>!p.stable),excluded=report.rows.length-other.length;
  const showFilter=report===bundle.archive && v.day===pinnedDates[0];
  get('filterNote').hidden=!showFilter;
  if(showFilter)text('filterNote',`Category check · Removing all ${excluded} stablecoin-only pools leaves ${other.length} pools: ${amount(compare(other,i,'USD').net,'USD')} / ${amount(compare(other,i,'SOL').net,'SOL')}.`);
  const cohort=`${rows.length} full-history pools: ${amount(base.net,unit)}. With two-day coverage: ${cross.count} pools, ${amount(cross[unit].net,unit)}. ${cross[unit].reversal?'One address can reverse':'No single address reverses'} that ${unit} change.`;
  text('cohortText',cohort+' Both comparisons precede any manual exclusion.');
  drawChart(v);text('range',`24 hours ending ${report.dates[i]}, compared with the previous 24 hours.`);
  text('prior',amount(current.prior,unit,compact,false));text('latest',amount(current.latest,unit,compact,false));text('change',amount(current.net,unit));get('change').className='number '+(current.net<0?'signal-down':'signal-up');
  const select=get('omit');select.replaceChildren(new Option('Include all in this category',''));
  for(const p of rows)select.add(new Option(`${label(p)} · ${p.address.slice(0,6)}`,p.address));select.value=omitted?.address||'';select.disabled=rows.length<2;
  drawPools(v);text('coverage',`${report.rows.length} of ${report.scanned} addresses qualified from ${report.start} through ${report.end}. Retrieved ${report.retrieved}.`);
  text('omitted',report.excluded.map(p=>p.name+' ('+p.address.slice(0,6)+'): '+p.reason).join('. '));
  get('share').href=shareHash(v);text('feedback','');get('manualCopy').hidden=true;
}
window.addEventListener('hashchange',render);
for(const b of document.querySelectorAll('[data-filter]'))b.onclick=()=>change({filter:b.dataset.filter,omitted:null});
for(const b of document.querySelectorAll('[data-unit]'))b.onclick=()=>change({unit:b.dataset.unit});
get('omit').onchange=e=>change({omitted:state.rows.find(p=>p.address===e.target.value)||null});
function download(blob,name){const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),5000);}
get('csv').onclick=()=>{
  const {active,report,day}=state;const records=[['UTC window end','Pool address','Pool','DEX','USD volume','SOL equivalent']];
  for(const p of active)report.dates.forEach((d,i)=>records.push([d,p.address,p.name,p.dex,p.USD[i],p.SOL[i]]));
  const quote=v=>'"'+String(typeof v==='string' && /^\s*[=+@-]/.test(v)?"'"+v:v).replaceAll('"','""')+'"';
  download(new Blob([records.map(r=>r.map(quote).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}),`pool-ledger-${day}.csv`);
};
function shareMetrics(v) {
  if(flipUnits(v)) return [['USD change',v.units.USD.net,'USD'],['SOL equivalent',v.units.SOL.net,'SOL']];
  const driver=v.omitted || v.base.flips[0] || v.base.sorted[0];
  return [[`Before · ${v.rows.length} pools`,v.base.net,v.unit],[driver?`Without ${driver.name} · ${venueName(driver.dex)}`:'After',driver?v.base.net-diff(driver,v.i,v.unit):0,v.unit]];
}
function makeCard(v) {
  const canvas=document.createElement('canvas');canvas.width=1200;canvas.height=675;
  const ctx=canvas.getContext('2d');ctx.fillStyle='#faf8f1';ctx.fillRect(0,0,1200,675);
  const ink='#142e31';
  function line(y){ctx.fillStyle='#a7b5aa';ctx.fillRect(56,y,1088,1);}
  function print(str,x,y,font,color=ink,width=1088){ctx.font=font;ctx.fillStyle=color;ctx.fillText(str,x,y,width);}
  print('Pool Ledger',56,67,'bold 34px Georgia');print(v.day+'  /  Solana USDC',755,65,'24px Georgia');line(89);
  print(`${v.archive?'Benchmark archive':'Rolling window'}  ·  ${v.active.length} pools  ·  ${v.filter==='all'?'All matched pools':'Stablecoin-only pools excluded'}${v.omitted?'  ·  One address omitted':''}`,56,135,'22px sans-serif');
  const words=narrative(v)[0].split(' ');let row='',y=211;ctx.font='52px Georgia';
  for(const word of words){const next=row?row+' '+word:word;if(row && ctx.measureText(next).width>1070){print(row,56,y,'52px Georgia');row=word;y+=61;}else row=next;}
  print(row,56,y,'52px Georgia');line(314);
  shareMetrics(v).forEach(([caption,value,unit],j)=>{
    const x=56+550*j;print(caption,x,365,'24px sans-serif',ink,516);
    print(amount(value,unit,unit==='SOL'&&flipUnits(v)?integer:compact),x,445,'58px Georgia',value<0?'#ad553c':'#11786c',520);
  });
  const driver=v.current.sorted[0];if(driver)print(`Largest move in view: ${label(driver)}  ·  ${amount(diff(driver,v.i,v.unit),v.unit)}`,56,526,'26px Georgia');
  line(571);print('Data: CoinGecko API & GeckoTerminal',56,623,'22px sans-serif');print('silang486.github.io/pool-ledger',755,623,'22px sans-serif',ink,390);
  return canvas;
}
get('png').onclick=()=>{
  const v=state;makeCard(v).toBlob(blob=>{if(blob){download(blob,`pool-ledger-${v.day}-${v.unit}-${v.filter}.png`);text('feedback','Share card downloaded.');}else text('feedback','PNG unavailable in this browser.');},'image/png');
};
async function copyText(value, message) {
  try {await navigator.clipboard.writeText(value); text('feedback',message);}
  catch {const field=get('manualCopy');field.hidden=false;field.value=value;field.focus();field.select();text('feedback','Select and copy the text below.');}
}
get('share').onclick=e=>{e.preventDefault(); return copyText(site+shareHash(state),'View link copied.');};
get('copy').onclick=async()=>{
  const v=state,metrics=shareMetrics(v).map(([label,n,u])=>`${label}: ${amount(n,u,flipUnits(v)&&u==='SOL'?integer:compact)}`).join(' / ');
  const category=v.filter==='all'?'matched cohort':'stablecoin-only pools excluded';
  const post=`Solana USDC · ${v.day} · ${category}${v.omitted?' · excluding '+label(v.omitted):''}\n${metrics}\nData: CoinGecko API & GeckoTerminal\n${site}${shareHash(v)}`;
  await copyText(post,'X post copied with a link to this view.');
};
render();
