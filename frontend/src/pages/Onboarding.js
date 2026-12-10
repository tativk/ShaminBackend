import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { apiRequest } from '../api';
import './PasswordRecovery.css';
import './Onboarding.css';

const digits = s => s.replace(/[۰-۹٠-٩]/g, d => String(d.charCodeAt(0) - (d >= '۰' ? 1776 : 1632)));
export default function Onboarding() {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const fromLogin = params.get('from') === 'login';
  const destination = params.get('from') === 'cart' ? '/cart' : '/dashboard';
  const [step, setStep] = useState(0);
  const [fields, setFields] = useState({ first_name:'', last_name:'', email:'', province:'', city:'', street:'', postal_code:'' });
  const [regions, setRegions] = useState([]);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [attempt, retry] = useState(0);
  useEffect(() => {
    let active = true;
    if (!localStorage.getItem('access') && !localStorage.getItem('access_token')) { navigate('/register', {replace:true}); return; }
    apiRequest('/auth/profile/').then(u => {
      if (!active) return;
      setFields(f => ({...f, first_name:u.first_name || '', last_name:u.last_name || '', email:u.email || ''}));
      const named = Boolean(u.first_name?.trim() && u.last_name?.trim());
      if (fromLogin && named) navigate('/dashboard', {replace:true});
      else setStep(named ? 3 : 2);
    }).catch(e => active && setError(e.message));
    return () => { active = false; };
  }, [navigate, attempt, fromLogin]);
  useEffect(() => {
    if (step !== 3) return;
    let active = true;
    apiRequest('/shipping/provinces/').then(r => active && setRegions(r)).catch(e => active && setError(e.message));
    return () => { active = false; };
  }, [step, attempt]);
  function bind(name) { return {value:fields[name], onChange:e => {const value=e.target.value;setFields(f => ({...f, [name]:name === 'postal_code' ? digits(value) : value, ...(name === 'province' ? {city:''} : {})}));}}; }
  async function submit(e) {
    e.preventDefault(); if (busy) return; setBusy(true); setError('');
    const { first_name, last_name, email, province, city, street, postal_code } = fields;
    try {
      if (step === 2) {
        if (!first_name.trim() || !last_name.trim()) throw new Error('نام و نام خانوادگی را وارد کنید.');
        const user = await apiRequest('/auth/profile/', {method:'PATCH', body:JSON.stringify({first_name:first_name.trim(),last_name:last_name.trim(),email:email.trim()})});
        localStorage.setItem('user', JSON.stringify(user)); window.dispatchEvent(new Event('session:changed'));
        if (destination === '/cart') navigate(destination, {replace:true}); else setStep(3);
      } else {
        if (!street.trim()) throw new Error('نشانی تحویل را وارد کنید.');
        await apiRequest('/auth/addresses/', {method:'POST', body:JSON.stringify({province,city,street:street.trim(),postal_code})});
        navigate(destination, {replace:true});
      }
    } catch (err) {setError(err.message);} finally {setBusy(false);}
  }
  return <main className="password-recovery onboarding" dir="rtl"><section className="password-recovery__card" aria-labelledby="onboard-title">
    <img className="password-recovery__logo" src="/logo.png" alt="شمین گالری" />
    <ol className="password-recovery__steps" aria-label="مراحل ثبت‌نام">{['شماره موبایل','مشخصات','آدرس'].map((label,i)=><li key={label} aria-current={step===i+1?'step':undefined}><span>{'۱۲۳'[i]}</span>{label}</li>)}</ol>
    <h1 id="onboard-title">{step===2?'دوست دارید با چه نامی صدایتان کنیم؟':step===3?'سفارش‌هایتان را کجا بفرستیم؟':'در حال دریافت حساب…'}</h1>
    {step>0 && <p>{step===2?'نام و نام خانوادگی برای ثبت سفارش لازم است.':'ثبت آدرس اختیاری است. اگر حالا ذخیره کنید، در خرید بعدی کافی است آن را انتخاب کنید.'}</p>}
    {error && <p className="password-recovery__error" role="alert">{error}</p>}
    {error && (!step || (step===3&&!regions.length)) && <button onClick={()=>{setError('');retry(n=>n+1);}}>تلاش دوباره</button>}
    {!step && error && <Link to="/Login">ورود مجدد</Link>}
    {step>0 && <form className="password-recovery__form" onSubmit={submit}><fieldset disabled={busy}>
      {step===2 ? <><label>نام<input key="first" autoComplete="given-name" required maxLength={50} {...bind('first_name')} /></label><label>نام خانوادگی<input autoComplete="family-name" required maxLength={50} {...bind('last_name')} /></label><label>ایمیل (اختیاری)<input dir="ltr" type="email" autoComplete="email" maxLength={254} {...bind('email')} /></label></> : <>
        <label>استان<select required {...bind('province')}><option value="">انتخاب استان</option>{regions.map(p=><option key={p.province}>{p.province}</option>)}</select></label>
        <label>شهر<select required disabled={!fields.province} {...bind('city')}><option value="">انتخاب شهر</option>{(regions.find(p=>p.province===fields.province)?.cities || []).map(c=><option key={c.id}>{c.city}</option>)}</select></label>
        <label>نشانی کامل<textarea rows="3" required autoComplete="street-address" placeholder="خیابان، کوچه، پلاک و واحد" maxLength={255} {...bind('street')} /></label>
        <label>کد پستی<input dir="ltr" autoComplete="postal-code" inputMode="numeric" pattern="[0-9]{10}" maxLength={10} required {...bind('postal_code')} /></label></>}
      <button className="password-recovery__submit" disabled={step===3 && !regions.length}>{busy?'در حال ذخیره…':step===2?'ذخیره مشخصات و ادامه':'ذخیره آدرس و پایان'}</button>
      {step===3 && <button className="password-recovery__text-button" type="button" onClick={()=>navigate(destination,{replace:true})}>فعلاً نه؛ موقع سفارش وارد می‌کنم</button>}
    </fieldset></form>}
  </section></main>;
}
