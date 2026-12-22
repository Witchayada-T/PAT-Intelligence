"""Requirement-grounded deterministic screening, not strategic approval."""
import json
import re
import hashlib
from functools import lru_cache
from pathlib import Path
RULES=json.loads((Path(__file__).resolve().parents[1]/'config/industry-scope.json').read_text(encoding='utf-8'))
EXCLUDED_TERMS=(
 'sport','sports','football','soccer','premier league','tennis','basketball','olympic','olympics',
 'celebrity','movie','movies','film','concert','music','gaming','video game','video games','esports',
 'กีฬา','ฟุตบอล','เทนนิส','บาสเกตบอล','โอลิมปิก','บันเทิง','ดารา','นักแสดง','ภาพยนตร์','คอนเสิร์ต','เพลง','เกม','อีสปอร์ต')
VERSION=hashlib.sha256(json.dumps(dict(rules=RULES,excluded=EXCLUDED_TERMS),ensure_ascii=False,sort_keys=True).encode()).hexdigest()
@lru_cache(maxsize=2048)
def word(term):
 return re.compile(r'(?<![a-z0-9])'+re.escape(term)+r'(?![a-z0-9])')

def matches(text,terms):
 return [term for term in terms if term.casefold() in text and
         (not term.isascii() or word(term.casefold()).search(text))]

def excluded(text):
 return bool(matches(text.casefold(),EXCLUDED_TERMS))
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
