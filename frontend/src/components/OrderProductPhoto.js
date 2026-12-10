import React, { useEffect, useState } from 'react';
import { FiPackage } from 'react-icons/fi';
import { apiRequest, getAssetUrl } from '../api';

function asset(value) {
  const path = typeof value === 'string' ? value.trim() : '';
  if (!path) return '';
  if (path.startsWith('blob:')) return path;
  if (path.startsWith('//')) return `https:${path}`;
  if (/^[a-z][\w+.-]*:/i.test(path) && !/^https?:\/\//i.test(path)) return '';
  return getAssetUrl(path);
}

const pending = new Map();
const photos = new Map();
function loadPhoto(id) {
  if (photos.has(id)) return Promise.resolve(photos.get(id));
  if (pending.has(id)) return pending.get(id);
  const request = apiRequest(`/products/${encodeURIComponent(id)}/`).then(p => {
    const url = asset(p?.main_image) || asset(p?.images?.find(img => img?.image)?.image);
    if (url) {
      if (photos.size >= 200) photos.delete(photos.keys().next().value);
      photos.set(id, url);
    }
    return url;
  }).finally(() => pending.delete(id));
  pending.set(id, request);
  return request;
}

function Photo({ direct, id, name }) {
  const [broken, setBroken] = useState([]);
  const [catalog, setCatalog] = useState('');
  const primary = direct && !broken.includes(direct) ? direct : '';
  useEffect(() => {
    if (primary || !id) return;
    let active = true;
    loadPhoto(id).then(url => { if (active) setCatalog(url); }).catch(() => {});
    return () => { active = false; };
  }, [primary, id]);
  const src = primary || (!broken.includes(catalog) && catalog);
  if (!src) return <FiPackage aria-label="تصویر محصول موجود نیست" role="img" style={{display:'block', margin:'auto', width:'50%', height:'100%'}} />;
  return <img src={src} alt={name || 'محصول'} onError={() => setBroken(prev => [...prev, src])} />;
}

export default function OrderProductPhoto({ product }) {
  const direct = asset(product.image);
  const id = String(product.productId ?? '');
  return <Photo key={`${id}:${direct}`} direct={direct} id={id} name={product.name} />;
}
