import React, { useEffect, useState } from 'react';
import api from '../services/api';

// Stored scan images ("/uploads/<uuid>.<ext>") are private: the backend serves them only to their
// owner at /disease/images/<name>, which needs the Bearer token. An <img> cannot send that header,
// so the image is fetched through the API client and shown from a temporary object URL.
// Any other src (a local preview's blob: URL) is used as is.
const UPLOAD_PREFIX = '/uploads/';

export const AuthImage = ({ src, alt, ...props }) => {
  const isStored = typeof src === 'string' && src.startsWith(UPLOAD_PREFIX);
  const [loaded, setLoaded] = useState({ src: null, url: null, failed: false });

  useEffect(() => {
    if (!isStored) return undefined;
    let objectUrl = null;
    let cancelled = false;
    const name = encodeURIComponent(src.slice(UPLOAD_PREFIX.length));
    api
      .get(`/disease/images/${name}`, { responseType: 'blob' })
      .then((res) => {
        if (cancelled) return;
        objectUrl = URL.createObjectURL(res.data);
        setLoaded({ src, url: objectUrl, failed: false });
      })
      .catch(() => {
        if (!cancelled) setLoaded({ src, url: null, failed: true });
      });
    return () => {
      cancelled = true;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [src, isStored]);

  if (!isStored) return <img src={src} alt={alt} {...props} />;
  // Ignore a result that belongs to a previous src.
  const current = loaded.src === src ? loaded : { url: null, failed: false };
  if (current.failed) {
    return (
      <span role="img" aria-label={`${alt} (image unavailable)`} style={{ ...props.style, display: 'inline-flex', alignItems: 'center', justifyContent: 'center', background: 'var(--bg-secondary)', color: 'var(--text-tertiary)', fontSize: 'var(--text-xs)' }}>
        Image unavailable
      </span>
    );
  }
  if (!current.url) {
    return <span aria-busy="true" aria-label={alt} style={{ ...props.style, display: 'inline-block', background: 'var(--bg-secondary)' }} />;
  }
  return <img src={current.url} alt={alt} {...props} />;
};
