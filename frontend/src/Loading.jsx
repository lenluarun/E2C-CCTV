import React from 'react';
import logo from '../../public/assets/brand/loading.png';

export default function Loading({label}) {
  return <div className="brand-loading" role="status" aria-label={label}>
    <img src={logo} alt="" />
  </div>;
}
