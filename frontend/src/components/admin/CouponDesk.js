import React, { useEffect, useState } from 'react';
import { apiRequest } from '../../api';

const path = '/cart/admin/coupons/';
export default function CouponDesk() {
  const [rows, setRows] = useState(null), [code, setCode] = useState(''), [percent, setPercent] = useState('');
  const [error, setError] = useState(''), [busy, setBusy] = useState(false);
  const load = () => apiRequest(path).then(setRows).catch(e => setError(e.message));
  useEffect(() => { load(); }, []);
  async function submit(e) {
    e.preventDefault(); setBusy(true); setError('');
    try {
      await apiRequest(path, {method:'POST', body: JSON.stringify({code, discount_percent:Number(percent)})});
      setCode(''); setPercent(''); await load();
    } catch (err) { setError(err.message); } finally { setBusy(false); }
  }
  return <section dir="rtl"><h2>کدهای تخفیف یک‌بارمصرف</h2>
    <form onSubmit={submit}><label>کد <input dir="ltr" required maxLength={32} pattern="[A-Za-z0-9_\-]+" value={code} onChange={e=>setCode(e.target.value)} /></label>{' '}
      <label>درصد <input type="number" required min="1" max="100" value={percent} onChange={e=>setPercent(e.target.value)} /></label>{' '}
      <button disabled={busy}>ساخت کد</button></form>
    <button type="button" onClick={load}>به‌روزرسانی وضعیت</button>
    {error && <p role="alert">{error}</p>}
    {rows && !rows.length && <p>هنوز کدی ثبت نشده است.</p>}
    <ul>{(rows || []).map(r=><li key={r.id}><b>{r.code}</b> · {r.discount_percent}٪ · {r.order_id ? `${r.order_status === 'pending' ? 'رزرو' : 'مصرف‌شده'} در سفارش ${r.order_id}` : (r.is_active ? 'آزاد' : 'غیرفعال')}
      {r.used_at ? ` · زمان مصرف: ${new Date(r.used_at).toLocaleString('fa-IR')}` : r.order_date ? ` · زمان ثبت سفارش: ${new Date(r.order_date).toLocaleString('fa-IR')}` : ''}</li>)}</ul>
  </section>;
}
