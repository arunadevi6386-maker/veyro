/* Data-only extensions of Veyro's existing versioned response registry. */
(function () {
    'use strict';
    const id = value => typeof value === 'string' && /^[a-z][a-z0-9_-]{0,31}$/.test(value);
    const finite = value => typeof value === 'number' && Number.isFinite(value) && Math.abs(value) <= 1e15;
    const text = (value, limit = 140, required = true) => typeof value === 'string' && value.length <= limit && (!required || !!value.trim());
    const node = (tag, content, className) => {
        const result = document.createElement(tag);
        if (content !== undefined) result.textContent = content;
        if (className) result.className = className;
        return result;
    };
    const operations = new Set(['add', 'subtract', 'multiply', 'divide', 'power', 'min', 'max', 'emi']);
    function validExpression(value, available, depth = 0, budget = {count: 0}) {
        if (++budget.count > 100 || depth > 8) return false;
        if (finite(value)) return true;
        if (!value || typeof value !== 'object' || Array.isArray(value)) return false;
        if (Object.keys(value).length === 1 && available.has(value.input)) return true;
        return operations.has(value.op) && Array.isArray(value.args) && value.args.length >= 2 && value.args.length <= 12
            && (!['divide', 'subtract', 'power'].includes(value.op) || value.args.length === 2)
            && (value.op !== 'emi' || value.args.length === 3)
            && value.args.every(arg => validExpression(arg, available, depth + 1, budget));
    }
    function calculate(value, inputs) {
        if (finite(value)) return value;
        if (Object.hasOwn(value, 'input')) return inputs[value.input];
        const args = value.args.map(arg => calculate(arg, inputs));
        let result;
        switch (value.op) {
        case 'add': result = args.reduce((a, b) => a + b, 0); break;
        case 'subtract': result = args[0] - args[1]; break;
        case 'multiply': result = args.reduce((a, b) => a * b, 1); break;
        case 'divide': result = args[1] === 0 ? NaN : args[0] / args[1]; break;
        case 'power': result = Math.abs(args[1]) > 1200 ? NaN : args[0] ** args[1]; break;
        case 'min': result = Math.min(...args); break;
        case 'max': result = Math.max(...args); break;
        case 'emi': {
            const [principal, annual, months] = args;
            if (principal < 0 || annual < 0 || months < 1 || months > 1200) throw new Error('Invalid loan parameters.');
            const rate = annual / 1200;
            result = rate === 0 ? principal / months : principal * rate / (1 - (1 + rate) ** -months);
            break;
        }
        default: throw new Error('Unsupported calculation.');
        }
        if (!finite(result)) throw new Error('Calculation is outside the supported range.');
        return result;
    }
    function validFields(fields, numeric) {
        return Array.isArray(fields) && fields.length >= 1 && fields.length <= 12
            && new Set(fields.map(f => f?.id)).size === fields.length && fields.every(f => {
                if (!f || !id(f.id) || !text(f.label, 90)) return false;
                if (['number', 'slider'].includes(f.kind)) return [f.min, f.max, f.step, f.value].every(finite)
                    && f.min < f.max && f.step > 0 && f.step <= f.max - f.min && f.value >= f.min && f.value <= f.max;
                if (numeric) return false;
                if (f.kind === 'text') return text(f.value || '', 500, false);
                if (f.kind === 'checkbox') return typeof f.value === 'boolean';
                return ['select', 'multiselect'].includes(f.kind) && Array.isArray(f.options) && f.options.length >= 1
                    && f.options.length <= 12 && new Set(f.options.map(o => o?.id)).size === f.options.length
                    && f.options.every(o => o && id(o.id) && text(o.label, 90));
            });
    }
    function validate(value) {
        if (!value || value.version !== 1 || !text(value.title)) return false;
        if (['calculator', 'form', 'preview'].includes(value.type) && !validFields(value.fields, value.type === 'calculator')) return false;
        if (value.type === 'calculator') {
            if (!Array.isArray(value.outputs) || !value.outputs.length || value.outputs.length > 8) return false;
            const available = new Set(value.fields.map(f => f.id));
            return value.outputs.every(o => {
                if (!o || !id(o.id) || available.has(o.id) || !text(o.label, 90) || !text(o.unit || '', 32, false)
                    || !validExpression(o.expression, available)) return false;
                available.add(o.id);
                return true;
            });
        }
        if (value.type === 'form') return text(value.submit_label || 'Submit', 24);
        if (value.type === 'preview') return text(value.template, 3000)
            && [...value.template.matchAll(/\{([a-z][a-z0-9_-]*)\}/g)].every(m => value.fields.some(f => f.id === m[1]));
        if (value.type === 'table') return Array.isArray(value.columns) && value.columns.length >= 1 && value.columns.length <= 12
            && value.columns.every(c => text(c, 90)) && Array.isArray(value.rows) && value.rows.length >= 1 && value.rows.length <= 100
            && value.rows.every(r => Array.isArray(r) && r.length === value.columns.length && r.every(c => finite(c) || text(c, 500, false)));
        if (value.type === 'diagram') return Array.isArray(value.nodes) && value.nodes.length >= 1 && value.nodes.length <= 24
            && value.nodes.every(n => n && id(n.id) && text(n.label, 120)) && new Set(value.nodes.map(n => n.id)).size === value.nodes.length
            && Array.isArray(value.edges) && value.edges.length <= 48 && value.edges.every(e => e && value.nodes.some(n => n.id === e.from)
                && value.nodes.some(n => n.id === e.to) && text(e.label || '', 100, false)) && ['flow', 'hierarchy', 'relationships'].includes(value.layout);
        return false;
    }
    function readValues(fields, controls) {
        const values = {};
        for (const f of fields) {
            const control = controls[f.id];
            let value = f.kind === 'checkbox' ? control.checked : f.kind === 'multiselect'
                ? [...control.selectedOptions].map(o => o.value) : control.value;
            if (value === '' || (Array.isArray(value) && !value.length)) {
                if (f.required) throw new Error(`${f.label} is required.`);
                continue;
            }
            if (['number', 'slider'].includes(f.kind)) {
                value = Number(value);
                if (!finite(value) || value < f.min || value > f.max) throw new Error(`${f.label} is outside its range.`);
            }
            values[f.id] = value;
        }
        return values;
    }
    function makeControls(value, group, saved) {
        const controls = {};
        for (const f of value.fields) {
            const label = node('label', undefined, 'veyro-tool-field');
            label.append(node('span', f.label + (f.unit ? ` (${f.unit})` : '') + (f.required ? ' *' : '')));
            const control = node(['select', 'multiselect'].includes(f.kind) ? 'select' : 'input');
            control.name = f.id;
            control.setAttribute('aria-label', f.label);
            control.required = f.required === true;
            if (f.options) {
                control.multiple = f.kind === 'multiselect';
                if (!control.multiple) control.append(node('option', 'Choose…'));
                for (const option of f.options) {
                    const item = node('option', option.label);
                    item.value = option.id;
                    item.selected = Array.isArray(saved[f.id]) ? saved[f.id].includes(option.id) : saved[f.id] === option.id;
                    control.append(item);
                }
                if (!control.multiple) control.options[0].value = '';
            } else {
                control.type = {slider: 'range', number: 'number', checkbox: 'checkbox', text: 'text'}[f.kind];
                if (['slider', 'number'].includes(f.kind)) {
                    control.min = f.min; control.max = f.max; control.step = f.step;
                    control.value = finite(saved[f.id]) && saved[f.id] >= f.min && saved[f.id] <= f.max ? saved[f.id] : f.value;
                } else if (f.kind === 'checkbox') control.checked = typeof saved[f.id] === 'boolean' ? saved[f.id] : f.value;
                else { control.maxLength = 500; control.value = typeof saved[f.id] === 'string' ? saved[f.id].slice(0, 500) : f.value || ''; }
            }
            controls[f.id] = control;
            label.append(control);
            if (f.kind === 'slider') {
                const current = node('output', control.value);
                control.addEventListener('input', () => { current.textContent = control.value; });
                label.append(current);
            }
            group.append(label);
        }
        return controls;
    }
    function table(value) {
        const wrapper = node('div', undefined, 'veyro-tool-table');
        wrapper.tabIndex = 0;
        wrapper.setAttribute('role', 'region'); wrapper.setAttribute('aria-label', value.title);
        const table = node('table'); table.append(node('caption', value.title + (value.data_kind === 'illustrative' ? ' · Illustrative data' : '')));
        const head = table.createTHead().insertRow();
        value.columns.forEach(label => { const c = node('th', label); c.scope = 'col'; head.append(c); });
        const body = table.createTBody();
        value.rows.forEach(row => { const tr = body.insertRow(); row.forEach(cell => tr.append(node('td', String(cell)))); });
        wrapper.append(table); return wrapper;
    }
    function diagram(value) {
        const figure = node('figure', undefined, 'veyro-tool-diagram');
        figure.append(node('figcaption', value.title));
        const ns = 'http://www.w3.org/2000/svg';
        const svg = document.createElementNS(ns, 'svg');
        const columns = Math.min(3, value.nodes.length), rows = Math.ceil(value.nodes.length / columns);
        svg.setAttribute('viewBox', `0 0 ${columns * 220} ${rows * 120}`);
        svg.setAttribute('aria-hidden', 'true');
        const positions = Object.fromEntries(value.nodes.map((n, i) => [n.id, {x: i % columns * 220 + 10, y: Math.floor(i / columns) * 120 + 10}]));
        const add = (tag, attrs, content) => { const el = document.createElementNS(ns, tag); Object.entries(attrs).forEach(([k, v]) => el.setAttribute(k, String(v))); if (content) el.textContent = content; svg.append(el); return el; };
        for (const e of value.edges) {
            const a = positions[e.from], b = positions[e.to];
            const x1 = a.x + 90, y1 = a.y + 60, x2 = b.x + 90, y2 = b.y;
            add('line', {x1, y1, x2, y2, stroke: 'currentColor', 'stroke-width': 2});
            const angle = Math.atan2(y2-y1, x2-x1), size = 9;
            add('path', {d: `M ${x2-size*Math.cos(angle-.4)} ${y2-size*Math.sin(angle-.4)} L ${x2} ${y2} L ${x2-size*Math.cos(angle+.4)} ${y2-size*Math.sin(angle+.4)}`, fill: 'none', stroke: 'currentColor', 'stroke-width': 2});
        }
        for (const n of value.nodes) {
            const p = positions[n.id];
            add('rect', {...p, width: 190, height: 70, rx: 10, class: 'veyro-tool-diagram-node'});
            const lines = n.label.match(/.{1,25}(?:\s|$)|.{1,25}/g) || [n.label];
            lines.slice(0, 4).forEach((line, i) => add('text', {x: p.x+8, y: p.y+17+i*15, fill: 'currentColor', 'font-size': 12}, line));
        }
        figure.append(svg);
        const list = node('ul');
        const names = Object.fromEntries(value.nodes.map(n => [n.id, n.label]));
        value.edges.forEach(e => list.append(node('li', `${names[e.from]} → ${names[e.to]}${e.label ? ` (${e.label})` : ''}`)));
        if (!value.edges.length) value.nodes.forEach(n => list.append(node('li', n.label)));
        figure.append(list); return figure;
    }
    function render(value, message) {
        if (!validate(value)) return null;
        if (value.type === 'table') return table(value);
        if (value.type === 'diagram') return diagram(value);
        if (!message || !isPersistedDatabaseId(message.dataset.messageId) || !isPersistedDatabaseId(message.dataset.conversationId)) return null;
        const form = node('form', undefined, `veyro-response-tool veyro-tool-${value.type}`);
        if (value.type === 'form') form.classList.add('veyro-response-options');
        const group = node('fieldset'); group.append(node('legend', value.title));
        const key = `veyro.tool.${message.dataset.conversationId}.${message.dataset.messageId}.${value.title}`;
        let saved = {};
        try { const stored = JSON.parse(localStorage.getItem(key) || '{}'); if (stored && typeof stored === 'object') saved = stored; } catch (_error) {}
        const controls = makeControls(value, group, saved);
        const output = node('div', undefined, 'veyro-tool-results');
        output.setAttribute('aria-live', 'polite');
        const status = node('span'); status.setAttribute('role', 'status');
        form.append(group, output, status);
        const update = () => {
            try {
                const inputs = readValues(value.fields, controls);
                localStorage.setItem(key, JSON.stringify(inputs));
                if (value.type === 'calculator') {
                    output.replaceChildren();
                    const format = new Intl.NumberFormat(undefined, {maximumFractionDigits: 2});
                    for (const o of value.outputs) {
                        const answer = calculate(o.expression, inputs);
                        if (!finite(answer)) throw new Error('Enter a value for each calculation input.');
                        inputs[o.id] = answer;
                        const line = node('div'); line.append(node('span', o.label), node('output', `${format.format(answer)}${o.unit ? ' ' + o.unit : ''}`));
                        line.dataset.outputId = o.id; output.append(line);
                    }
                    if (value.chart) {
                        const plot = createResponseChart({type: 'bar', title: value.title, labels: value.outputs.map(o => o.label), values: value.outputs.map(o => inputs[o.id])});
                        if (plot) output.append(plot);
                    }
                } else if (value.type === 'preview') output.textContent = value.template.replace(/\{([a-z][a-z0-9_-]*)\}/g, (_, name) => String(inputs[name] ?? ''));
                status.textContent = '';
            } catch (error) { output.replaceChildren(); status.textContent = error.message; }
        };
        form.addEventListener('input', update);
        form.addEventListener('change', update);
        if (value.type === 'form') {
            const submit = node('button', value.submit_label || 'Submit'); submit.type = 'submit'; form.append(submit);
            form.addEventListener('submit', async event => {
                event.preventDefault();
                if (form.dataset.submitted || group.disabled || Number(activeConversationId) !== Number(message.dataset.conversationId)) return;
                if (askInFlight || isMediaComposerMode() || input.value.trim() || composerAttachments.length || composerSelectedContext || editResendMode) { status.textContent = 'Finish or clear the current draft before continuing.'; return; }
                try {
                    const answers = readValues(value.fields, controls);
                    if (!Object.keys(answers).length) throw new Error('Provide at least one answer.');
                    group.disabled = submit.disabled = true;
                    await sendMessage({message: value.fields.filter(f => Object.hasOwn(answers, f.id)).map(f => `${f.label}: ${answers[f.id]}`).join('\n'), suppressAttachments: true,
                        optionSelection: {message_id: Number(message.dataset.messageId), values: answers}});
                } catch (error) { status.textContent = error.message; }
                finally { if (!form.dataset.submitted) { group.disabled = submit.disabled = false; status.textContent ||= 'Submission could not be confirmed. Reopen the conversation before retrying.'; } }
            });
        } else { form.addEventListener('submit', event => event.preventDefault()); update(); }
        return form;
    }
    window.VeyroResponseTools = Object.freeze({render, validate, calculate, validExpression});
})();
