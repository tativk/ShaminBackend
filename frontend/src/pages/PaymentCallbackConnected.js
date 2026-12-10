import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { apiRequest } from '../api';
import PaymentCallback from './PaymentCallback';

/**
 * اتصال صفحه‌ی نتیجه‌ی پرداخت به بک‌اند.
 * نتیجه پرداخت فقط با پاسخ بک‌اند مشخص می‌شود.
 */
export default function PaymentCallbackPage() {
  const [params] = useSearchParams();
  const authority = params.get('Authority') || '';
  const gatewayStatus = params.get('Status') || '';
  const [result, setResult] = useState({
    key: 'pending',
    orderId: null,
    referenceId: null,
  });

  useEffect(() => {
    if (!authority) {
      setResult({ key: 'unknown', orderId: null, referenceId: null });
      return;
    }
    let ignore = false;
    apiRequest(
      `/orders/payment/callback/?Authority=${encodeURIComponent(authority)}&Status=${encodeURIComponent(gatewayStatus)}`,
    )
      .then((data) => {
        if (ignore) return;
        // پاسخ موفق: {detail, order_id, ref_id} یا {detail, status} برای تراکنش پردازش‌شده
        const serverStatus = data.status;
        let key = 'unknown';
        if (data.ref_id || serverStatus === 'paid') key = 'success';
        else if (serverStatus === 'cancelled') key = 'cancelled';
        else if (serverStatus === 'pending') key = 'pending';
        else if (serverStatus === 'failed') key = 'failed';
        setResult({
          key,
          orderId: data.order_id ?? null,
          referenceId: data.ref_id ?? null,
        });
      })
      .catch(() => {
        if (ignore) return;
        setResult({
          key: 'unknown',
          orderId: null,
          referenceId: null,
        });
      });
    return () => { ignore = true; };
  }, [authority, gatewayStatus]);

  return (
    <PaymentCallback
      status={result.key}
      orderId={result.orderId}
      referenceId={result.referenceId}
    />
  );
}
