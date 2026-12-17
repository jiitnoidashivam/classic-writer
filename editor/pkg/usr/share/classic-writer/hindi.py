"""Local Hindi word composition."""
import re

WORDS = dict(pair.split(':') for pair in """
namaste:नमस्ते namaskar:नमस्कार hindi:हिंदी hindee:हिन्दी main:मैं mai:मैं mein:में me:में
mera:मेरा meri:मेरी mere:मेरे mujhe:मुझे maine:मैंने ham:हम hum:हम hamara:हमारा
tum:तुम tumhara:तुम्हारा tu:तू aap:आप aapka:आपका aapki:आपकी apna:अपना
kya:क्या kyun:क्यों kyu:क्यों kyon:क्यों kaise:कैसे kaisi:कैसी kaisa:कैसा
hai:है hain:हैं ho:हो hun:हूँ hoon:हूँ tha:था thi:थी the:थे hoga:होगा
ka:का ki:की ke:के ko:को se:से aur:और or:और par:पर pe:पे tak:तक ne:ने
nahi:नहीं nahin:नहीं nai:नई haan:हाँ han:हाँ ha:हाँ achha:अच्छा accha:अच्छा achi:अच्छी
theek:ठीक thik:ठीक bahut:बहुत bohot:बहुत kuch:कुछ sab:सब ab:अब abhi:अभी
dhanyavaad:धन्यवाद dhanyawad:धन्यवाद shukriya:शुक्रिया shivam:शिवम naam:नाम
aaj:आज kal:कल ghar:घर dost:दोस्त dosto:दोस्तों baat:बात baad:बाद saath:साथ
raha:रहा rahi:रही rahe:रहे kar:कर karna:करना karo:करो karte:करते
ja:जा jao:जाओ gaya:गया gayi:गई gaye:गए milte:मिलते milenge:मिलेंगे
likh:लिख likhna:लिखना padh:पढ़ padhna:पढ़ना yeh:यह woh:वह ye:ये vo:वो
kaam:काम school:स्कूल phone:फ़ोन whatsapp:व्हाट्सऐप india:इंडिया bharat:भारत
pyaar:प्यार pyar:प्यार duniya:दुनिया zindagi:ज़िंदगी khana:खाना pani:पानी
""".split())
CONSONANTS=dict(pair.split(':') for pair in """
ksh:क्ष gy:ज्ञ jn:ज्ञ chh:छ kh:ख gh:घ ch:च jh:झ th:थ dh:ध ph:फ bh:भ sh:श
tr:त्र shr:श्र k:क q:क़ g:ग c:क j:ज t:त d:द n:न p:प b:ब m:म y:य r:र
l:ल v:व w:व s:स h:ह f:फ़ z:ज़ x:क्स
""".split())
VOWELS={'aa':('आ','ा'),'ai':('ऐ','ै'),'au':('औ','ौ'),'ee':('ई','ी'),'ii':('ई','ी'),
        'oo':('ऊ','ू'),'uu':('ऊ','ू'),'a':('अ',''),'i':('इ','ि'),'u':('उ','ु'),
        'e':('ए','े'),'o':('ओ','ो')}
def hinglish(raw):
    word=raw.lower()
    if word in WORDS:return WORDS[word]
    out=[];last_consonant=False;i=0
    while i<len(word):
        key=next((word[i:i+n] for n in (3,2,1) if i+n<=len(word) and (word[i:i+n] in VOWELS or word[i:i+n] in CONSONANTS)),None)
        if not key:out.append(word[i]);i+=1;last_consonant=False;continue
        if key in VOWELS:
            out.append(VOWELS[key][int(last_consonant)]);last_consonant=False
        else:
            if last_consonant:out.append('्')
            out.append(CONSONANTS[key]);last_consonant=True
        i+=len(key)
    return ''.join(out)

KEYS=dict(zip('vbm,dxtpNVBM<rnuiQce;jyolg','अइउएकगजचछटठडढतदनपफबमयरलवसह'))
KEYS.update(dict(zip('khqwsaS','ाीुूेंै')))
KEYS.update({'f':'ि',chr(96):'ृ','~':'्','A':'।','%':'ः','¡':'ँ','=':'त्र','K':'ज्ञ','J':'श्र',
             'L':'स्','R':'त्','U':'न्','E':'म्','P':'च्','T':'ज्','Y':'ल्','O':'व्','H':'भ्','F':'थ्',
             'D':'क्','X':'ग्','C':'ब्','I':'प्','B':'ठ','G':'ळ','W':'ॅ','+':'़',
             'vks':'ओ','vkS':'औ','vk':'आ','bZ':'ई',',s':'ऐ','ks':'ो','kS':'ौ','[k':'ख',
             '[':'ख्','?k':'घ','?':'घ्','Fk':'थ','/k':'ध','/':'ध्','Hk':'भ',"'k":'श',"'":'श्',
             '"k':'ष','"':'ष्',')':'द्ध','#':'रु','{k':'क्ष','{':'क्ष्','Z':'र्'})
def remington(raw):
    tokens=[];i=0
    while i<len(raw):
        key=next((k for k in (raw[i:i+3],raw[i:i+2],raw[i]) if k in KEYS),raw[i])
        tokens.append(KEYS.get(key,key));i+=len(key)
    text=''.join(tokens);consonant='[क-हक़-य़]़?'
    text=re.sub('ि((?:'+consonant+'्)*'+consonant+')',r'\1ि',text)
    if 'Z' in raw:text=re.sub('((?:'+consonant+'्)*'+consonant+'[ािीुूृेैोौंँ]*)र्',r'र्\1',text)
    return text

KEYS.update({'.':'ण्','.k':'ण','z':'्र','Å':'ऊ','_':'ऋ','>':'झ','¥':'ञ','³':'ङ','Ø':'क्र','æ':'द्र','ç':'प्र','%':'ः',':':'रू','º':'ह्','d+':'क़','x+':'ग़','t+':'ज़','M+':'ड़','<+':'ढ़','Q+':'फ़'})

# Search the installed offline Hindi dictionary using a phonetic Latin spelling.
from functools import lru_cache
from pathlib import Path
ROMAN=dict(zip('कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह',
    'k kh g gh ng ch chh j jh ny t th d dh n t th d dh n p ph b bh m y r l v sh sh s h'.split()))
SIGNS=dict(zip('ािीुूृेैोौंँ','aa i ee u oo ri e ai o au n n'.split()))
INDEPENDENT=dict(zip('अआइईउऊऋएऐओऔ','a aa i ee u oo ri e ai o au'.split()))
def romanize(word):
    out=[];pending=False
    for c in word:
        if c in ROMAN:
            if pending:out.append('a')
            out.append(ROMAN[c]);pending=True
        elif c=='़':continue
        elif c=='्':pending=False
        else:
            if c in 'ंँ' and pending:out.append('a')
            out.append(SIGNS.get(c,INDEPENDENT.get(c,c)));pending=False
    return ''.join(out)
def sound_key(word):
    for a,b in [('aa','a'),('ee','i'),('ii','i'),('oo','u'),('uu','u'),('w','v')]:
        word=word.replace(a,b)
    return word
@lru_cache(maxsize=1)
def dictionary_index():
    import os,sqlite3
    from pathlib import Path
    dbfile=Path(os.environ.get('CW_HOME',''))/'hunspell/phonetic.sqlite'
    if os.environ.get('CW_HOME') and dbfile.is_file():
        class Index:
            def get(self,k,default):
                row=self.db.execute('select words from lookup where k=?',(k,)).fetchone()
                return row[0].split() if row else default
        result=Index()
        result.db=sqlite3.connect(dbfile.as_uri()+'?mode=ro',uri=True)
        return result
    index={}
    for path in sorted(__import__('paths').dictionary_files('hi*.dic'))[:1]:
        try:
            with path.open(encoding='utf-8-sig',errors='replace') as file:
                for line in file:
                    word=line.split('/',1)[0].strip().split()
                    if not word or not re.fullmatch('[ऀ-ॿ]+',word[0]):continue
                    key=sound_key(romanize(word[0]));pool=index.setdefault(key,[])
                    if len(pool)<12 and word[0] not in pool:pool.append(word[0])
        except OSError:pass
    return index
KEYS.update({'|':'द्य','}':'द्व','Ù':'त्त्','Ùk':'त्त','ä':'क्त','à':'ह्न','á':'ह्य','³':'ङ','³+':'ङ़'})

# Common ambiguous spellings and familiar names. These supplement the general
# phonetic model and the offline dictionary supplied by the Debian dependency.
COMMON = {
    'panwar': ('पंवार','पँवार','पंवर','पवार','पनवार','पन्वर'),
    'pawar': ('पवार','पँवार'),
    'kam': ('काम','कम'), 'kamal': ('कमल','कमाल'),
    'vikas': ('विकास','विकस'), 'vikash': ('विकाश','विकास'),
    'shiv': ('शिव','शिव्'), 'shiva': ('शिव','शिवा'),
    'shivam': ('शिवम','शिवम्'), 'shiksha': ('शिक्षा','शिक्शा'),
    'bhagwan': ('भगवान','भगवन्'), 'bhagwaan': ('भगवान',),
    'vidyalaya': ('विद्यालय',), 'vidyalay': ('विद्यालय',),
    'vidya': ('विद्या',), 'hindi': ('हिंदी','हिन्दी'), 'hindee': ('हिन्दी','हिंदी'),
    'pani': ('पानी','पनि'), 'kitab': ('किताब','कितब'), 'kitaab': ('किताब',),
    'parivar': ('परिवार',), 'pariwar': ('परिवार',), 'mata': ('माता','मत'),
    'pita': ('पिता','पीता'), 'shanti': ('शांति','शान्ति'), 'sanjay': ('संजय','सञ्जय'),
    'ankit': ('अंकित','अन्कित'), 'ang': ('अंग','अँग'),
    'main': ('मैं','में','मैन'), 'mein': ('में','मैं'), 'ki': ('की','कि'),
    'hai': ('है','हैं'), 'hain': ('हैं','है'), 'kal': ('कल','काल'),
    'aur': ('और','ओर'), 'or': ('और','ओर'), 'bindi': ('बिंदी','बिन्दी'),
}
def phonetic_variants(raw):
    """Rank alternative vowel lengths, schwas and nasal consonants at token level."""
    word=raw.lower()
    states={0:[(0,'',False)]}
    for pos in range(len(word)):
        current=states.pop(pos,[])
        if not current:continue
        token=next((word[pos:pos+n] for n in (3,2,1) if pos+n<=len(word) and
                    (word[pos:pos+n] in CONSONANTS or word[pos:pos+n] in VOWELS)),word[pos])
        end=pos+len(token);pool=states.setdefault(end,[])
        for cost,prefix,pending in current:
            if token in VOWELS:
                variants={'a':('a','aa'),'i':('i','ee'),'u':('u','oo')}.get(token,(token,))
                for order,v in enumerate(variants):pool.append((cost+order,prefix+VOWELS[v][int(pending)],False))
            else:
                consonant=CONSONANTS.get(token,token)
                pool.append((cost,prefix+('्' if pending else '')+consonant,True))
                if pending:pool.append((cost+1,prefix+consonant,True))
                if token in ('n','m') and prefix and end<len(word) and word[end] not in 'aeiou':
                    pool.append((cost+1,prefix+'ं',False));pool.append((cost+2,prefix+'ँ',False))
        states[end]=sorted(set(pool))[:48]
    return [text for _,text,_ in sorted(states.get(len(word),[]))]
@lru_cache(maxsize=2048)
def suggestions(raw):
    if len(raw)>64:return (hinglish(raw),raw)
    primary=hinglish(raw);key=sound_key(raw.lower())
    dic=dictionary_index();matches=dic.get(key,[])
    variants=phonetic_variants(raw)
    ranked=[*COMMON.get(raw.lower(),()),*([primary] if raw.lower() in WORDS else []),*matches,primary,*variants]
    result=list(dict.fromkeys(ranked))
    return tuple([w for w in result if w!=raw][:8]+[raw])
