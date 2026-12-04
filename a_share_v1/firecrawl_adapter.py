"""Convert saved Firecrawl targeted-query responses into analyzer input.

Accepts a manifest of one verified page response per asset; never calls APIs.
"""
import argparse
import json
from pathlib import Path
from analyze import analyze


def convert(manifest):
    assets = []
    costs = []
    for item in manifest['pages']:
        response = item['response']
        if response.get('error') or response.get('success') is False:
            raise ValueError('Firecrawl response failed')
        answer = response.get('answer')
        if not isinstance(answer, str):
            raise ValueError('Firecrawl answer must be a JSON string')
        rows = json.loads(answer)
        if not isinstance(rows, list):
            raise ValueError('answer must be a JSON array of date/close rows')
        assets.append({k: item[k] for k in ('symbol', 'kind', 'basis', 'source_url', 'retrieved_at')} | {'rows': rows})
        cost = response.get('creditsCost')
        if cost is not None and (type(cost) not in (int, float) or cost < 0):
            raise ValueError('invalid credit cost')
        costs.append(cost)
    result = {'market': 'CN', 'currency': 'CNY', 'provider': 'firecrawl',
              'as_of': manifest['as_of'], 'last_session': manifest['last_session'],
              'credits': sum(costs) if all(c is not None for c in costs) else None,
              'assets': assets}
    analyze(result)  # Reject malformed or incomplete histories before export.
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest', type=Path)
    p.add_argument('output', type=Path)
    args = p.parse_args()
    try:
        result = convert(json.loads(args.manifest.read_text(encoding='utf-8')))
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
        p.exit(2, f'Invalid manifest: {exc}\n')


if __name__ == '__main__':
    main()
