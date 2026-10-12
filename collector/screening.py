"""Requirement-grounded deterministic screening, not strategic approval."""
import json
import re
import hashlib
from pathlib import Path
RULES=json.loads((Path(__file__).resolve().parents[1]/'config/industry-scope.json').read_text(encoding='utf-8'))
VERSION=hashlib.sha256(json.dumps(RULES,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
def matches(text,terms):
 return [term for term in terms if (re.search(r'(?<![a-z0-9])'+re.escape(term.casefold())+r'(?![a-z0-9])',text) if term.isascii() else term.casefold() in text)]
def screen(text):
 text=text.casefold();direct=matches(text,RULES['direct'])
 if direct:return 'direct',['กทท. โดยตรง: '+', '.join(direct)]
 reasons=[]
 for category in RULES['categories']:
  found=matches(text,category['terms'])
  if not found:continue
  required=category.get('requires',[])
  if required and not matches(text,required):continue
  reasons.append(category['label']+': '+', '.join(found))
 return ('industry_candidate',reasons) if reasons else ('general',[])
