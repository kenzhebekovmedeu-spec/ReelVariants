"""Offline picture-first template selection for ReelVariants."""
import html
import shutil
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def esc(s):return html.escape(str(s),quote=True)

CSS="""*{box-sizing:border-box}body{margin:0;background:#101821;color:#f7f5ee;font:16px "Segoe UI",system-ui,sans-serif}button,input{font:inherit}button{cursor:pointer}button:focus-visible,a:focus-visible,input:focus-visible{outline:3px solid #d9eeff;outline-offset:3px}header,main,footer{max-width:1450px;margin:auto;padding:28px 40px}header{padding-top:44px;padding-bottom:22px}.wordmark{display:flex;align-items:center;gap:12px;font-weight:700;font-size:18px;letter-spacing:.2px}.mark{width:24px;height:24px;display:grid;place-items:center;background:#b5d2f1;color:#0e1722;font:800 16px system-ui;border-radius:5px}h1{font-size:clamp(38px,5.2vw,68px);line-height:1.06;letter-spacing:-.045em;margin:20px 0 12px;max-width:950px}header p,.section-note,footer p{color:#b7c5d2;line-height:1.55;max-width:880px;margin:0 0 14px}.bar{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:26px 0 0;padding:18px 0;border-top:1px solid #344353;border-bottom:1px solid #344353}.bar button,.secondary{background:transparent;color:#e6edf5;border:1px solid #526171;padding:9px 13px;border-radius:5px;font-weight:600}.bar button[aria-pressed="true"]{background:#bbd8f2;color:#101821;border-color:#bbd8f2}.search{background:#1b2937;color:#fff;border:1px solid #526171;padding:10px 13px;border-radius:5px;flex:1;min-width:180px}.group{margin-bottom:39px}.group h2{font-size:31px;letter-spacing:-.02em;margin:0 0 8px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,330px),1fr));gap:22px}.card{display:flex;flex-direction:column;border-bottom:1px solid #526171;background:#192531;overflow:hidden;min-width:0;border-radius:6px 6px 0 0}.thumb{display:block;padding:0;border:0;width:100%;background:#101821;text-align:left;position:relative}.thumb img{display:block;width:100%;height:auto;aspect-ratio:8/5;object-fit:contain}.thumb:hover{outline:2px solid #bbd8f2;outline-offset:-2px}.content{padding:16px 18px;display:flex;flex-direction:column;flex:1;gap:9px}.content h3{margin:0;font-size:21px;line-height:1.24}.meta{font-size:13px;color:#a8b7c6;margin:0}.desc{font-size:14px;color:#ccd7e3;line-height:1.45;margin:0;min-height:40px}.actions{margin-top:auto;display:flex;gap:8px;flex-wrap:wrap}.primary{background:#bbd8f2;color:#101821;border:0;border-radius:4px;padding:10px 12px;font-weight:700}.primary[aria-pressed="true"]{background:#daf1b4}.secondary{font-size:14px}.id{font:12px Consolas,monospace;color:#a6c9ea;overflow-wrap:anywhere;margin:0}.selection{position:sticky;bottom:0;background:#182634;border-top:1px solid #536779;box-shadow:0 -5px 18px #0005;padding:13px 40px;display:flex;gap:12px;align-items:center;z-index:2}.selection output{flex:1}.selection button{white-space:nowrap}.selection[hidden],[hidden]{display:none!important}.empty{padding:24px;border:1px solid #526171;color:#c4d2e1}.asset-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:12px;margin:18px 0}figure{margin:0;padding:10px;background:#d8d4c6;color:#181b20;text-align:center;border-radius:4px}figure img{width:100%;height:100px;object-fit:contain}figcaption{font:12px Consolas,monospace}summary{cursor:pointer;font-weight:600}dialog{width:min(940px,96vw);max-height:94vh;overflow:auto;background:#182634;border:1px solid #526171;color:#fff;border-radius:8px;padding:18px}dialog::backdrop{background:#090f17db}dialog header{padding:0 0 12px;display:flex;gap:12px;align-items:center;justify-content:space-between}dialog h2{margin:0;font-size:23px}#media img{display:block;width:100%;height:auto}#media video{display:block;max-width:100%;height:min(63vh,620px);margin:auto}#media p{color:#bacbdc;line-height:1.45}.copyfallback{width:min(95%,880px);margin:10px auto;display:block;background:#101821;color:white;border:1px solid #8295a9;min-height:90px;padding:9px}@media(min-width:1180px){.grid{grid-template-columns:repeat(4,minmax(0,1fr))}.group:first-of-type .grid{grid-template-columns:repeat(3,minmax(0,1fr))}}@media(max-width:640px){header,main,footer{padding:22px 16px}.grid{gap:16px}.selection{padding:12px 16px;flex-wrap:wrap}.selection output{width:100%;flex:auto}.bar{gap:8px}h1{font-size:37px}}"""
JS="""const chosen=new Map(),filterButtons=[...document.querySelectorAll('[data-filter]')], cards=[...document.querySelectorAll('.card')], modal=document.querySelector('#modal'), media=document.querySelector('#media');let filter='all';const search=document.querySelector('#search'), selection=document.querySelector('#selection'),out=document.querySelector('#selected'), fallback=document.querySelector('#fallback'), empty=document.querySelector('#empty'),ru=document.documentElement.lang==='ru';function filterCards(){const query=search.value.trim().toLowerCase();for(const c of cards){const matches=(filter==='all'||c.dataset.group===filter||c.dataset.format===filter||filter==='webgl'&&c.dataset.engine==='webgl');c.hidden=!(matches&&c.textContent.toLowerCase().includes(query));}for(const g of document.querySelectorAll('.group'))g.hidden=![...g.querySelectorAll('.card')].some(c=>!c.hidden);empty.hidden=cards.some(c=>!c.hidden);}filterButtons.forEach(b=>b.onclick=()=>{filter=b.dataset.filter;filterButtons.forEach(x=>x.setAttribute('aria-pressed',String(x===b)));filterCards()});search.oninput=filterCards;function update(){selection.hidden=!chosen.size;out.textContent=[...chosen.keys()].join(' / ');for(const b of document.querySelectorAll('[data-select]')){const yes=chosen.has(b.dataset.select);b.setAttribute('aria-pressed',String(yes));b.textContent=yes?(ru?'Выбрано':'Selected'):(b.closest('.card').dataset.group==='studio'?(ru?'Выбрать стиль':'Choose style'):(ru?'Выбрать вставку':'Choose insert'));}fallback.hidden=true;document.querySelector('#copy').textContent=ru?'Копировать выбор для Codex':'Copy choice for your agent';}document.querySelectorAll('[data-select]').forEach(b=>b.onclick=()=>{const id=b.dataset.select;if(chosen.has(id))chosen.delete(id);else chosen.set(id,b.closest('.card').dataset.group);update()});document.querySelector('#clear').onclick=()=>{chosen.clear();update()};document.querySelector('#copy').onclick=async()=>{const entries=[...chosen.entries()];const a=entries.filter(x=>x[1]==='studio').map(x=>x[0]), b=entries.filter(x=>x[1]==='motion').map(x=>x[0]);const msg='$reelvariants '+[a.length?(ru?'Стиль монтажа: ':'Studio style: ')+a.join(', '):'',b.length?(ru?'Анимационные вставки: ':'Motion inserts: ')+b.join(', '):''].filter(Boolean).join('. ');try{await navigator.clipboard.writeText(msg);document.querySelector('#copy').textContent=ru?'Скопировано':'Copied'}catch(e){fallback.hidden=false;fallback.value=msg;fallback.focus();fallback.select()}};document.querySelectorAll('[data-open]').forEach(b=>b.onclick=()=>{const c=b.closest('.card');document.querySelector('#modal-title').textContent=c.querySelector('h3').textContent;media.replaceChildren();if(c.dataset.video){const v=document.createElement('video');v.src=c.dataset.video;v.controls=true;v.playsInline=true;v.preload='metadata';media.append(v);}else{const i=document.createElement('img');i.src=c.dataset.cover;i.alt=c.querySelector('h3').textContent;media.append(i);const p=document.createElement('p');p.textContent=ru?'Кадры исходной анимации. Для живого просмотра откройте установленную 3D Motion Library. Это отдельная вставка, не полный монтаж.':'Actual source animation frames. For live playback open your installed 3D Motion Library. This is an insert, not a complete edit.';media.append(p);}modal.showModal()});document.querySelector('#close').onclick=()=>modal.close();modal.onclose=()=>{if(!modal.open)media.replaceChildren();};filterCards();"""

def build_gallery(folder,studio,assets,motion,lang):
    ru=lang=="ru"
    folder=Path(folder)
    if folder.exists() and any(folder.iterdir()):
        raise ValueError("Choose a new or empty gallery folder.")
    folder.mkdir(parents=True,exist_ok=True)
    covers=folder/"covers";covers.mkdir()
    art=folder/"art";art.mkdir()
    motion_dir=ROOT/"assets"/"motion3d"
    chunks={"studio":[],"motion":[]}
    for row in studio:
        slug=row["id"]
        cover=Path(row["cover"])
        if not row["ready"] or not cover.is_file():raise ValueError("Missing verified Studio preview: "+slug)
        for key in ("preview","poster"):
            p=Path(row[key]);shutil.copyfile(p,folder/p.name)
        shutil.copyfile(cover,covers/(slug+".jpg"))
        title=row["ru"] if ru else row["title"]
        desc=row["ru_description"] if ru else row["description"]
        meta=("Из озвучки / " if ru else "Voiceover / ")+row["collection"] if row.get("voice_only") else row["collection"]
        chunks["studio"].append(card(slug,title,desc,meta,"9:16", "studio",ru,video=Path(row["preview"]).name))
    for row in motion:
        slug=row["id"]
        cover=motion_dir/row["cover"]
        if not cover.is_file():raise ValueError("Missing motion preview cover: "+slug)
        shutil.copyfile(cover,covers/(slug+".jpg"))
        fmt="9:16" if row["height"]>row["width"] else "16:9"
        title=row["ru_title"] if ru else row["title"]
        # Names are localized; keep short technical summary readable without translating claims.
        desc=row["ru_description"] if ru else row["card_description"]
        meta=f'{row["kind"]} / {row["duration"]:.1f}s'
        chunks["motion"].append(card(slug,title,desc,meta,fmt,"motion",ru,engine="webgl" if row["kind"].startswith("WebGL") else "perspective"))
    asset_cards=[]
    for a in assets:
        p=Path(a["path"]);shutil.copyfile(p,art/p.name)
        asset_cards.append(f'<figure><img loading="lazy" src="art/{esc(p.name)}" alt="{esc(a["description"])}"><figcaption>{esc(a["id"])}</figcaption></figure>')
    heading="Выберите монтаж" if ru else "Choose your edit"
    lead=("Выберите стиль целого ролика или добавьте отдельную 3D-анимацию. Все карточки собраны из реальных кадров доступных шаблонов." if ru else "Choose a complete edit style or add an individual motion insert. Every cover uses real frames from the available examples.")
    filters=[("all","Все" if ru else "All"),("studio","Монтаж" if ru else "Studio"),("motion","Вставки" if ru else "Motion inserts"),("9:16","9:16"),("16:9","16:9"),("webgl","WebGL")]
    buttons=''.join(f'<button data-filter="{k}" aria-pressed="{str(k=="all").lower()}">{label}</button>' for k,label in filters)
    sections=[]
    for group,title,note in [
        ("studio",f"Стили монтажа ({len(studio)})" if ru else f"Complete edit styles ({len(studio)})","Выберите стиль для всего ролика. Внутри есть реальные MP4-превью." if ru else "Choose a style for the whole edit. Play the actual rendered MP4 examples."),
        ("motion",f"Анимационные вставки ({len(motion)})" if ru else f"Motion inserts ({len(motion)})","Библиотека отдельных сцен и эффектов, не 25 готовых монтажей. Примеры интерфейсов используют демонстрационные числа." if ru else "Individual reusable scenes and effects, not 25 complete edits. Example interfaces use fictional demo metrics.")]:
        sections.append(f'<section class="group"><h2>{title}</h2><p class="section-note">{note}</p><div class="grid">{"".join(chunks[group])}</div></section>')
    search="Найти по названию или ID" if ru else "Search by name or ID"
    copy="Копировать выбор для Codex" if ru else "Copy choice for your agent"
    clear="Сбросить" if ru else "Clear"
    empty="Нет шаблонов по этому фильтру." if ru else "No templates match this filter."
    label="Оригинальные графические ассеты (24)" if ru else "Included original graphic assets (24)"
    close="Закрыть" if ru else "Close"
    page=f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ReelVariants • {heading}</title><style>{CSS}</style></head><body><header><div class="wordmark"><span class="mark">R</span>ReelVariants / Template Library</div><h1>{heading}</h1><p>{lead}</p><div class="bar" aria-label="Filters">{buttons}<input class="search" id="search" type="search" placeholder="{search}" aria-label="{search}"></div></header><main>{"".join(sections)}<p id="empty" class="empty" hidden>{empty}</p><details><summary>{label}</summary><div class="asset-grid">{"".join(asset_cards)}</div></details></main><aside class="selection" id="selection" hidden><output id="selected" aria-live="polite"></output><button id="copy" class="primary">{copy}</button><button id="clear" class="secondary">{clear}</button><textarea class="copyfallback" id="fallback" aria-label="{copy}" readonly hidden></textarea></aside><dialog id="modal"><header><h2 id="modal-title"></h2><button class="secondary" id="close">{close}</button></header><div id="media"></div></dialog><script>{JS}</script></body></html>'
    (folder/"index.html").write_text(page,encoding="utf8")
    return folder/"index.html"

def card(slug,title,desc,meta,fmt,group,ru,video="",engine=""):
    src=f"covers/{slug}.jpg"
    preview="Смотреть пример" if ru else "View example"
    choose=("Выбрать стиль" if group=="studio" else "Выбрать вставку") if ru else ("Choose style" if group=="studio" else "Choose insert")
    return f'<article class="card" data-group="{group}" data-engine="{engine}" data-format="{fmt}" data-cover="{src}" data-video="{esc(video)}"><button class="thumb" data-open aria-label="{esc(preview+": "+title)}"><img loading="lazy" src="{src}" alt="{esc(title)}"></button><div class="content"><p class="meta">{esc(meta)} / {fmt}</p><h3>{esc(title)}</h3><p class="desc">{esc(desc)}</p><p class="id">{esc(slug)}</p><div class="actions"><button class="secondary" data-open>{preview}</button><button class="primary" aria-pressed="false" data-select="{esc(slug)}">{choose}</button></div></div></article>'
