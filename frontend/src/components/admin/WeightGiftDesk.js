import React from 'react';
import './WeightGiftDesk.css';
import { apiRequest } from '../../api';

const endpoint = '/cart/admin/weight-gifts/';
const states = {available: 'قابل استفاده', pending: 'در انتظار پرداخت', used: 'استفاده‌شده'};
export default function WeightGiftDesk() {
  const [state, setState] = React.useState('available');
  const [page, setPage] = React.useState(1);
  const [version, refresh] = React.useReducer(n => n + 1, 0);
  const [data, setData] = React.useState(null);
  const [weight, setWeight] = React.useState(30);
  const [percent, setPercent] = React.useState('10');
  const [busy, setBusy] = React.useState(false);
  const submitting = React.useRef(false);
  const [error, setError] = React.useState('');
  const [loadError, setLoadError] = React.useState('');
  const [notice, setNotice] = React.useState('');
  React.useEffect(() => {
    let current = true;
    setLoadError(''); setData(null);
    apiRequest(`${endpoint}?state=${state}&page=${page}`, {cache:'no-store'}).then(result => {
      if (current) setData(result);
    }).catch(err => { if (current) setLoadError(err.message || 'فهرست دریافت نشد.'); });
    return () => { current = false; };
  }, [state, page, version]);
  async function create(event) {
    event.preventDefault();
    if (submitting.current) return;
    submitting.current = true; setBusy(true); setError(''); setNotice('');
    try {
      const result = await apiRequest(endpoint, {method:'POST', body:JSON.stringify({weight, percent:Number(percent)})});
      setState('available'); setPage(1); refresh(); setNotice(`کد ساخته شد: ${result.code}`);
    } catch (err) { setError(err.message || 'کد ساخته نشد.'); }
    finally { submitting.current = false; setBusy(false); }
  }
  const [confirm, setConfirm] = React.useState('');
  async function remove(code) {
    if (submitting.current) return;
    submitting.current = true; setBusy(true); setError(''); setNotice('');
    try {
      await apiRequest(endpoint, {method:'DELETE', body:JSON.stringify({code})});
      if (data.results.length === 1 && page > 1) setPage(page-1);
      setNotice('کد حذف شد و دیگر در سبد خرید قابل استفاده نیست.');
    } catch (err) { setError(err.message || 'حذف انجام نشد.'); }
    finally { setConfirm(''); submitting.current=false; setBusy(false); refresh(); }
  }
  function navigate(key, n) { setConfirm(''); setError(''); setNotice(''); setState(key); setPage(n); refresh(); }
  const fa = n => Number(n).toLocaleString('fa-IR');
  async function copy(code) {
    try { await navigator.clipboard.writeText(code); setNotice('کد کپی شد؛ آن را برای مشتری بفرستید.'); }
    catch { setNotice('کد را انتخاب و دستی کپی کنید.'); }
  }
  return <section className="wg" dir="rtl" aria-label="کدهای تخفیف عطر">
    <header><small>مدیریت تخفیف‌ها</small><h2>کدهای تخفیف عطر</h2><p>هر کد برای یک سفارش و فقط برای وزن انتخابی معتبر است. کد را خصوصی برای مشتری بفرستید.</p></header>
    <form onSubmit={create}><label>وزن عطر<select value={weight} onChange={e=>setWeight(Number(e.target.value))}>{[10,15,20,30,50,100].map(w=><option key={w} value={w}>{fa(w)} گرم</option>)}</select></label>
    <label>درصد تخفیف<input required type="number" min="1" max="100" step="1" value={percent} onChange={e=>setPercent(e.target.value)} /></label><button className="wg-primary" disabled={busy}>ساخت کد</button></form>
    <div role="status">{notice}</div>{error && <p role="alert">{error}</p>}
    <nav aria-label="وضعیت کدها">{Object.entries(states).map(([key,label])=><button type="button" disabled={busy} aria-pressed={state===key} key={key} onClick={()=>navigate(key,1)}>{label}</button>)}</nav>
    {loadError ? <p role="alert">{loadError} <button onClick={refresh}>تلاش دوباره</button></p> : !data ? <p>در حال دریافت کدها…</p> : <>
    {!data.results.length ? <p className="wg-empty">کدی در این بخش نیست.</p> : <ul>{data.results.map(row=><li key={row.code}>
      <div className="wg-info"><span>{fa(row.percent)}٪ تخفیف</span><b>عطر {fa(row.weight)} گرمی</b><code dir="ltr">{row.code}</code></div>
      {state==='available' && (confirm===row.code ? <div className="wg-actions"><strong>این کد حذف شود؟</strong><button disabled={busy} onClick={()=>setConfirm('')}>انصراف</button><button disabled={busy} className="wg-danger" onClick={()=>remove(row.code)}>تأیید حذف</button></div> : <div className="wg-actions"><button disabled={busy} onClick={()=>copy(row.code)}>کپی کد</button><button disabled={busy} className="wg-danger" onClick={()=>setConfirm(row.code)}>حذف</button></div>)}
    </li>)}</ul>}
    {(data.previous || data.next) && <footer><button disabled={busy||!data.previous} onClick={()=>navigate(state,page-1)}>قبلی</button> صفحه {fa(page)} <button disabled={busy||!data.next} onClick={()=>navigate(state,page+1)}>بعدی</button></footer>}</>}
  </section>;
}
