import { useEffect, useState } from "react";
import { apiRequest, getAssetUrl } from "../api";
export function cover(path) {
  if (!path) return "/logo512.png";
  if (path.startsWith("/media/")) return getAssetUrl(path);
  // The upload serializer forces HTTPS even on the local HTTP development server.
  if (/^https:\/\/(localhost|127\.0\.0\.1)(:\d+)?\/media\//i.test(path)) {
    const media = new URL(path),
      api = new URL(getAssetUrl("/media/"), window.location.origin);
    if (api.protocol === "http:" && api.host === media.host)
      return api.origin + media.pathname + media.search;
  }
  return /^https?:\/\//i.test(path) || /^\/(?!\/)/.test(path)
    ? path
    : "/logo512.png";
}
export function publicPost(p) {
  return {
    ...p,
    image: cover(p.image),
    readingTime: p.reading_time,
    imageCaption: p.image_caption,
    content: Array.isArray(p.sections) ? p.sections : [],
  };
}
export function usePublishedPosts() {
  const [state, set] = useState({ posts: [], loading: true, error: false });
  const [attempt, retry] = useState(0);
  useEffect(() => {
    let active = true;
    set({ posts: [], loading: true, error: false });
    apiRequest("/blog/")
      .then((rows) => {
        if (active)
          set({ posts: rows.map(publicPost), loading: false, error: false });
      })
      .catch(() => {
        if (active) set({ posts: [], loading: false, error: true });
      });
    return () => {
      active = false;
    };
  }, [attempt]);
  return { ...state, retry: () => retry((v) => v + 1) };
}
