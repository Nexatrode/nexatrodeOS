// SPDX-License-Identifier: BSD-2-Clause
const style = document.getElementById('box').style;
const names = ['margin-top', 'margin-right', 'margin-bottom', 'margin-left', 'padding-top', 'padding-right', 'padding-bottom', 'padding-left', 'border-top-width', 'border-right-width', 'border-bottom-width', 'border-left-width', 'border-top-color', 'border-left-style'];
const values = names.map(name => style.getPropertyValue(name));
const priorities = names.map(name => style.getPropertyPriority(name));
const serialized = style.cssText;
style.cssText = serialized;
const copy = document.createElement('div');
copy.style.cssText = style.cssText;
__httpsCheck('inline-review-roundtrip', serialized.includes('margin:') && serialized.includes('padding:') && names.every((name, i) => style.getPropertyValue(name) === values[i] && style.getPropertyPriority(name) === priorities[i] && copy.style.getPropertyValue(name) === values[i] && copy.style.getPropertyPriority(name) === priorities[i]));
