// SPDX-License-Identifier: BSD-2-Clause
const box = document.getElementById('box');
const style = box.style;
let step = 0;
__httpsCheck('inline-review-box-attribute', style.getPropertyValue('padding-top') === '4px' && style.getPropertyValue('border-top-width') === '2px');
document.getElementById('action').addEventListener('click', () => {
    if (++step === 1) {
        style.setProperty('padding-top', '8px');
        style.setProperty('border-top-width', '3px');
        __httpsCheck('inline-review-box-updated', style.getPropertyValue('padding-top') === '8px' && style.getPropertyValue('border-top-width') === '3px' && style.paddingTop === '8px' && style.borderTopWidth === '3px');
    } else {
        style.cssText = 'display:block;width:110px;height:45px;padding-top:6px;border-top-width:4px;border-top-style:solid;border-top-color:#336699;background-color:#123abc;color:#ffffff';
        __httpsCheck('inline-review-box-css-text', style.paddingTop === '6px' && style.borderTopWidth === '4px' && style.width === '110px');
    }
});
