import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { FiArrowLeft, FiCheck, FiCopy, FiClock, FiAlertCircle, FiX, FiShoppingBag } from 'react-icons/fi';
import './PaymentCallback.css';

const STATES = {
  success: {
    label: 'پرداخت موفق',
    title: 'پرداخت با موفقیت تأیید شد',
    description: 'پرداخت شما تأیید و سفارش شما ثبت شد. از اعتماد شما به گالری شمین سپاسگزاریم.',
    icon: FiCheck,
    note: 'برای مشاهده و پیگیری سفارش، به حساب کاربری خود مراجعه کنید.',
  },
  failed: {
    label: 'پرداخت ناموفق',
    title: 'پرداخت تأیید نشد',
    description: 'پرداخت این سفارش تأیید نشد. لطفاً وضعیت سفارش را در حساب کاربری خود بررسی کنید.',
    icon: FiAlertCircle,
    note: 'در صورت کسر وجه، پیش از پرداخت مجدد، وضعیت تراکنش را با پشتیبانی پیگیری کنید.',
  },
  cancelled: {
    label: 'پرداخت لغو شد',
    title: 'پرداخت این سفارش لغو شد',
    description: 'پرداخت این سفارش تکمیل نشد. برای بررسی جزئیات، به حساب کاربری خود مراجعه کنید.',
    icon: FiX,
    note: 'این سفارش به‌عنوان پرداخت‌شده ثبت نشده است.',
  },
  pending: {
    label: 'در حال بررسی',
    title: 'در انتظار نتیجه پرداخت',
    description: 'نتیجه نهایی پرداخت هنوز مشخص نشده است. لطفاً برای بررسی مجدد، این صفحه را تازه‌سازی کنید.',
    icon: FiClock,
    note: 'تا مشخص شدن نتیجه، از پرداخت مجدد خودداری کنید.',
  },
  unknown: {
    label: 'وضعیت نامشخص',
    title: 'نتیجه پرداخت در دسترس نیست',
    description: 'در حال حاضر امکان دریافت نتیجه تراکنش وجود ندارد. لطفاً وضعیت سفارش را در حساب کاربری بررسی کنید.',
    icon: FiAlertCircle,
    note: 'تا مشخص شدن وضعیت تراکنش، از پرداخت مجدد خودداری کنید.',
  },
};

// Presentational page only. Pass verified data through props when integrating later.
// URL parameters intentionally do not determine payment success.
export default function PaymentCallback({ status = 'unknown', orderId = null, referenceId = null }) {
  const stateKey = Object.prototype.hasOwnProperty.call(STATES, status) ? status : 'unknown';
  const state = STATES[stateKey];
  const StatusIcon = state.icon;
  const [copyMessage, setCopyMessage] = useState('');

  const copyReference = async () => {
    try {
      await navigator.clipboard.writeText(String(referenceId));
      setCopyMessage('کد پیگیری کپی شد.');
    } catch {
      setCopyMessage('کپی خودکار انجام نشد؛ کد پیگیری را انتخاب و کپی کنید.');
    }
  };

  return (
    <main className={`payment-callback payment-callback--${stateKey}`} dir="rtl">
      <section className="payment-callback__hero" aria-label="گالری شمین">
        <img className="payment-callback__hero-image" src="/banner-cart.png" alt="" />
        <div className="payment-callback__hero-inner">
          <div className="payment-callback__hero-copy">
            <span className="payment-callback__eyebrow">SHAMIN GALLERY</span>
            <p className="payment-callback__hero-title">انتخابی از جنس شما</p>
            <p className="payment-callback__hero-description">عطر، زیبایی و جزئیاتی که ماندگار می‌شوند.</p>
          </div>
        </div>
      </section>

      <div className="payment-callback__container">
        <section className="payment-callback__card" aria-labelledby="payment-result-title">
          <div className="payment-callback__result" role="status" aria-live="polite" aria-atomic="true">
            <div className="payment-callback__status-icon" aria-hidden="true"><StatusIcon /></div>
            <span className="payment-callback__badge">{state.label}</span>
            <h1 id="payment-result-title">{state.title}</h1>
            <p className="payment-callback__description">{state.description}</p>
          </div>

          <div className="payment-callback__receipt">
            <div className="payment-callback__receipt-heading">
              <FiShoppingBag aria-hidden="true" />
              <h2>جزئیات تراکنش</h2>
            </div>
            <dl className="payment-callback__details">
              <div className="payment-callback__detail">
                <dt>شماره سفارش</dt>
                <dd><bdi>{orderId == null ? '—' : String(orderId)}</bdi></dd>
              </div>
              <div className="payment-callback__detail">
                <dt>وضعیت پرداخت</dt>
                <dd className="payment-callback__detail-status">{state.label}</dd>
              </div>
              {stateKey === 'success' && (
                <div className="payment-callback__detail payment-callback__detail--reference">
                  <dt>کد پیگیری پرداخت</dt>
                  <dd>
                    <bdi className="payment-callback__reference">{referenceId == null ? '—' : String(referenceId)}</bdi>
                    {referenceId && (
                      <button className="payment-callback__copy" type="button" onClick={copyReference} aria-label="کپی کد پیگیری">
                        <FiCopy aria-hidden="true" />
                      </button>
                    )}
                  </dd>
                </div>
              )}
            </dl>
            {copyMessage && <p className="payment-callback__copy-message" role="status">{copyMessage}</p>}
          </div>

          <div className="payment-callback__actions">
            <Link className="payment-callback__button payment-callback__button--primary" to="/">
              بازگشت به فروشگاه <FiArrowLeft aria-hidden="true" />
            </Link>
            <Link className="payment-callback__button payment-callback__button--secondary" to="/dashboard">مشاهده حساب کاربری</Link>
          </div>
          <p className="payment-callback__note">{state.note}</p>
        </section>
        <p className="payment-callback__signature">با احترام، گالری شمین</p>
      </div>
    </main>
  );
}
