import json

path = 'part2-vm/config/openclaw.json'
content = open(path, encoding='utf-8').read()
updated = content.replace('ROUTER_URL_FROM_PART1_BUILD_REPORT', 'https://openclaw-llm-router.fasg-router.workers.dev/v1')
open(path, 'w', encoding='utf-8').write(updated)
print('Done.')
try:
    data = json.loads(updated)
    def find_base_url(d):
        if isinstance(d, dict):
            for k, v in d.items():
                if k.lower() in ('baseurl', 'base_url') and isinstance(v, str):
                    return v
                result = find_base_url(v)
                if result:
                    return result
        return None
    url = find_base_url(data)
    print('baseURL =', url if url else 'updated — check file manually')
except:
    print('JSON parse check skipped — file was updated')
