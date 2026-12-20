"""Bounded data-only interactive tools. No model code or external actions."""
import math
import re

ID = re.compile(r'[a-z][a-z0-9_-]{0,31}')
OPERATIONS = {'add', 'subtract', 'multiply', 'divide', 'power', 'min', 'max', 'emi'}


def text(value, maximum=140, required=True):
    if not isinstance(value, str) or len(value) > maximum or (required and not value.strip()):
        raise ValueError('Invalid tool text.')
    return value.strip()


def number(value):
    if type(value) not in (int, float) or not math.isfinite(value) or abs(value) > 1e15:
        raise ValueError('Invalid tool number.')
    return value


def identifier(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ValueError('Invalid tool identifier.')
    return value


def fields_schema(fields, numeric_only=False):
    if not isinstance(fields, list) or not 1 <= len(fields) <= 12:
        raise ValueError('A tool needs between one and twelve fields.')
    result = []
    for field in fields:
        if not isinstance(field, dict):
            raise ValueError('Invalid field.')
        kind = field.get('kind')
        if kind not in ('number', 'slider', 'text', 'checkbox', 'select', 'multiselect') or (numeric_only and kind not in ('number', 'slider')):
            raise ValueError('Unsupported field.')
        item = {'id': identifier(field.get('id')), 'label': text(field.get('label'), 90), 'kind': kind,
                'required': field.get('required') is True}
        if kind in ('number', 'slider'):
            item.update(min=number(field.get('min', 0)), max=number(field.get('max', 1e9)), step=number(field.get('step', 1)))
            if item['min'] >= item['max'] or item['step'] <= 0 or item['step'] > item['max'] - item['min']:
                raise ValueError('Invalid input range.')
            item['value'] = number(field.get('value', item['min']))
            if not item['min'] <= item['value'] <= item['max']:
                raise ValueError('Default is out of range.')
            item['unit'] = text(field.get('unit', ''), 32, False)
        elif kind in ('select', 'multiselect'):
            options = field.get('options')
            if not isinstance(options, list) or not 1 <= len(options) <= 12:
                raise ValueError('Invalid field options.')
            item['options'] = [{'id': identifier(o.get('id')), 'label': text(o.get('label'), 90)} for o in options if isinstance(o, dict)]
            if len(item['options']) != len(options) or len({o['id'] for o in item['options']}) != len(options):
                raise ValueError('Duplicate field options.')
        elif kind == 'checkbox':
            item['value'] = field.get('value') is True
        else:
            item['value'] = text(field.get('value', ''), 500, False)
        result.append(item)
    if len({f['id'] for f in result}) != len(result):
        raise ValueError('Duplicate field identifier.')
    return result


def expression_schema(value, available, depth=0, budget=None):
    budget = [0] if budget is None else budget
    budget[0] += 1
    if depth > 8 or budget[0] > 100:
        raise ValueError('Calculation is too complex.')
    if type(value) in (int, float):
        return number(value)
    if not isinstance(value, dict):
        raise ValueError('Invalid expression.')
    if set(value) == {'input'} and value['input'] in available:
        return {'input': value['input']}
    operation, args = value.get('op'), value.get('args')
    if not isinstance(operation, str) or operation not in OPERATIONS or not isinstance(args, list) or not 2 <= len(args) <= 12:
        raise ValueError('Unsupported operation.')
    if operation in ('divide', 'subtract', 'power') and len(args) != 2 or operation == 'emi' and len(args) != 3:
        raise ValueError('Invalid calculation arguments.')
    return {'op': operation, 'args': [expression_schema(arg, available, depth+1, budget) for arg in args]}


def evaluate_expression(value, inputs):
    if type(value) in (int, float):
        return number(value)
    if 'input' in value:
        return number(inputs[value['input']])
    args = [evaluate_expression(a, inputs) for a in value['args']]
    op = value['op']
    try:
        if op == 'add': result = sum(args)
        elif op == 'subtract': result = args[0] - args[1]
        elif op == 'multiply': result = math.prod(args)
        elif op == 'divide': result = args[0] / args[1]
        elif op == 'power':
            if abs(args[1]) > 1200: raise ValueError('Exponent exceeds limit.')
            result = args[0] ** args[1]
        elif op == 'min': result = min(args)
        elif op == 'max': result = max(args)
        elif op == 'emi':
            principal, annual_rate, months = args
            if principal < 0 or annual_rate < 0 or not 1 <= months <= 1200:
                raise ValueError('Invalid loan parameters.')
            rate = annual_rate / 1200
            result = principal / months if rate == 0 else principal * rate / (1 - (1 + rate) ** -months)
        else: raise ValueError('Unsupported operation.')
        return number(result)
    except (ZeroDivisionError, OverflowError, TypeError) as error:
        raise ValueError('Calculation is outside the supported range.') from error


def validate_tool(value):
    kind = value['type']
    result = {'version': 1, 'type': kind, 'title': text(value.get('title'))}
    if kind in ('calculator', 'form', 'preview'):
        result['fields'] = fields_schema(value.get('fields'), kind == 'calculator')
    if kind == 'calculator':
        outputs = value.get('outputs')
        if not isinstance(outputs, list) or not 1 <= len(outputs) <= 8:
            raise ValueError('Invalid calculation outputs.')
        available = {f['id'] for f in result['fields']}
        result['outputs'] = []
        for output in outputs:
            if not isinstance(output, dict): raise ValueError('Invalid output.')
            key = identifier(output.get('id'))
            if key in available: raise ValueError('Duplicate output identifier.')
            item = {'id': key, 'label': text(output.get('label'), 90), 'unit': text(output.get('unit', ''), 32, False),
                    'expression': expression_schema(output.get('expression'), available)}
            result['outputs'].append(item)
            available.add(key)
        result['chart'] = value.get('chart') is True
    elif kind == 'form':
        result['submit_label'] = text(value.get('submit_label', 'Submit'), 24)
    elif kind == 'preview':
        result['template'] = text(value.get('template'), 3000)
        references = re.findall(r'\{([a-z][a-z0-9_-]*)\}', result['template'])
        if any(key not in {f['id'] for f in result['fields']} for key in references):
            raise ValueError('Unknown preview field.')
    elif kind == 'table':
        columns, rows = value.get('columns'), value.get('rows')
        if not isinstance(columns, list) or not 1 <= len(columns) <= 12 or not isinstance(rows, list) or not 1 <= len(rows) <= 100:
            raise ValueError('Invalid table dimensions.')
        result['columns'] = [text(c, 90) for c in columns]
        result['rows'] = []
        for row in rows:
            if not isinstance(row, list) or len(row) != len(columns): raise ValueError('Invalid table row.')
            result['rows'].append([number(c) if type(c) in (int, float) else text(c, 500, False) for c in row])
        result['data_kind'] = value.get('data_kind', 'factual')
        if result['data_kind'] not in ('illustrative', 'factual'): raise ValueError('Invalid table provenance.')
    elif kind == 'diagram':
        nodes, edges = value.get('nodes'), value.get('edges')
        if not isinstance(nodes, list) or not 1 <= len(nodes) <= 24 or not isinstance(edges, list) or len(edges) > 48:
            raise ValueError('Invalid diagram size.')
        result['nodes'] = [{'id': identifier(n.get('id')), 'label': text(n.get('label'), 120)} for n in nodes if isinstance(n, dict)]
        ids = {n['id'] for n in result['nodes']}
        if len(ids) != len(nodes): raise ValueError('Duplicate diagram node.')
        result['edges'] = []
        for edge in edges:
            if not isinstance(edge, dict) or not isinstance(edge.get('from'), str) or not isinstance(edge.get('to'), str) or edge['from'] not in ids or edge['to'] not in ids:
                raise ValueError('Unknown diagram endpoint.')
            result['edges'].append({'from': edge['from'], 'to': edge['to'], 'label': text(edge.get('label', ''), 100, False)})
        result['layout'] = value.get('layout', 'flow')
        if result['layout'] not in ('flow', 'hierarchy', 'relationships'): raise ValueError('Unsupported diagram layout.')
    else:
        raise ValueError('Unsupported tool.')
    return result


def validate_answers(group, answers):
    if not isinstance(answers, dict) or set(answers) - {f['id'] for f in group['fields']}:
        raise ValueError('Invalid form fields.')
    result = {}
    for field in group['fields']:
        key, kind = field['id'], field['kind']
        value = answers.get(key)
        if value is None or value == '' or value == []:
            if field['required']: raise ValueError(f"{field['label']} is required.")
            continue
        if kind in ('number', 'slider'):
            value = number(value)
            if not field['min'] <= value <= field['max']: raise ValueError(f"{field['label']} is outside its range.")
        elif kind == 'checkbox':
            if type(value) is not bool: raise ValueError('Invalid checkbox.')
        elif kind in ('select', 'multiselect'):
            values = value if kind == 'multiselect' else [value]
            allowed = {o['id'] for o in field['options']}
            if not isinstance(values, list) or any(not isinstance(v, str) or v not in allowed for v in values) or len(values) != len(set(values)):
                raise ValueError('Invalid form selection.')
        else:
            value = text(value, 500, False)
        result[key] = value
    if not result: raise ValueError('Provide at least one answer.')
    return result
