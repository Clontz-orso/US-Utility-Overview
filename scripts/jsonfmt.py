"""Write the dataset one record per line, so a data refresh produces a diff people can review."""
import json

LIST_KEYS = ('ops', 'rcs', 'u')  # one array element per line
DICT_KEYS = ('bas',)             # one entry per line


def _c(v):
    return json.dumps(v, separators=(',', ':'), ensure_ascii=False)


def format_records(data):
    out = ['{']
    keys = list(data)
    for n, k in enumerate(keys):
        v, end = data[k], (',' if n < len(keys) - 1 else '')
        if k in LIST_KEYS:
            out.append(f' {_c(k)}: [')
            out += ['  ' + _c(x) + (',' if i < len(v) - 1 else '') for i, x in enumerate(v)]
            out.append(' ]' + end)
        elif k in DICT_KEYS:
            items = list(v.items())
            out.append(f' {_c(k)}: {{')
            out += ['  ' + _c(a) + ': ' + _c(b) + (',' if i < len(items) - 1 else '') for i, (a, b) in enumerate(items)]
            out.append(' }' + end)
        else:
            out.append(f' {_c(k)}: {_c(v)}{end}')
    out.append('}')
    return '\n'.join(out) + '\n'


def dump_records(data, path):
    text = format_records(data)
    assert json.loads(text) == data
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
