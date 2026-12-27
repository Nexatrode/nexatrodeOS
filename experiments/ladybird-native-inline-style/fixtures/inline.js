// SPDX-License-Identifier: BSD-2-Clause
window.addEventListener('error', event => __httpsCheck('inline-error', false, event.message));
const box = document.getElementById('box');
const declaration = box.style;
let step = 0;
let detached = false;
__httpsCheck('inline-ready', declaration === box.style && declaration.width === '220px' && declaration.height === '80px' && declaration.length === 5 && declaration.item(0) === 'display');
document.getElementById('action').addEventListener('click', () => {
    ++step;
    if (step === 1) {
        box.style.width = '240px';
        box.style.height = '100px';
        box.style.backgroundColor = '#229966';
        box.style.color = '#2233cc';
        __httpsCheck('inline-named', declaration === box.style && declaration.getPropertyValue('width') === '240px' && box.getAttribute('style').includes('background-color'));
    } else if (step === 2) {
        declaration.setProperty('width', '260px', 'important');
        __httpsCheck('inline-important', declaration.width === '260px' && declaration.getPropertyPriority('width') === 'important');
    } else if (step === 3) {
        const previousHeight = declaration.height;
        declaration.height = null;
        const nullCleared = declaration.height === '';
        declaration.height = previousHeight;
        __httpsCheck('inline-null-clears', nullCleared);
        declaration.setProperty('width', '300px', 'invalid-priority');
        declaration.setProperty('height', 'nonsense');
        declaration.setProperty('background-image', 'url(/inline-probe.png)');
        declaration.setProperty('--unported', '42px');
        declaration.setProperty('--inline-accent', '#118844');
        declaration.setProperty('width', 'var(--unported)');
        const inheritedAccent = getComputedStyle(document.getElementById('child')).color === 'rgb(17, 136, 68)';
        __httpsCheck('inline-custom-property', declaration.width === '42px' && declaration.height === '100px' && declaration.getPropertyValue('background-image') === '' && declaration.getPropertyValue('--unported') === '42px' && inheritedAccent);
    } else if (step === 4) {
        const removed = declaration.removeProperty('width');
        const empty = declaration.width === '';
        box.style = 'height:60px;width:230px;background-color:#8844bb;color:#ffffff';
        __httpsCheck('inline-putforwards', removed === '260px' && empty && declaration === box.style && declaration.width === '230px' && declaration.getPropertyPriority('width') === '' && declaration.cssText === box.getAttribute('style'));
    } else if (step === 5) {
        box.removeAttribute('style');
        __httpsCheck('inline-removed', declaration === box.style && declaration.length === 0 && declaration.cssText === '');
    } else if (step === 6) {
        let denied = false;
        try { box.setAttribute('onclick', 'throw new Error(\"unprovided handler\")'); } catch (error) { denied = true; }
        __httpsCheck('inline-sink-guard', denied && box.getAttribute('onclick') === null);
        box.setAttribute('style', 'display:none');
        __httpsCheck('inline-hidden', declaration === box.style && declaration.display === 'none');
    } else if (step === 7) {
        box.setAttribute('style', 'display:block;width:200px;height:90px;background-color:#2266cc;color:#eecc11');
        __httpsCheck('inline-replaced', declaration === box.style && declaration.height === '90px' && declaration.width === '200px');
    }
});
document.getElementById('detach').addEventListener('click', () => {
    if (!detached) {
        box.parentNode.removeChild(box);
        declaration.cssText = 'height:72px;background-color:#cc8800;color:#11aa44';
        declaration.setProperty('width', '210px', 'important');
        __httpsCheck('inline-detached', !box.isConnected && declaration === box.style && declaration.height === '72px' && declaration.width === '210px');
    } else {
        document.getElementById('container').appendChild(box);
        __httpsCheck('inline-reattached', box.isConnected && box.style === declaration && declaration.getPropertyPriority('width') === 'important');
    }
    detached = !detached;
});
