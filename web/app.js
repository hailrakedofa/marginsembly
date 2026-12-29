'use strict';
const $=s=>document.querySelector(s), esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const app=$('#app'), box=$('#dialog'), roles=['Supports','Qualifies','Challenges','Context'], kinds=['Paraphrase','Quotation','Observation'];
let books=[],book,tab='Desk',q='',sf='',tf='*',rf='',page=0,cols=0,workTheme='',editor,after,busy=false,pendingAction=false;
const d=()=>book.doc, find=(a,id)=>a.find(x=>x.id===id), notes=()=>d().cards, src=id=>find(d().sources,id), theme=id=>find(d().themes,id), uid=()=>crypto.randomUUID().replaceAll('-','');
// Same-titled source names must be distinguishable before a writer chooses one.
function sourceLabel(s){
  if(!s)return 'Missing source';
  const matches=d().sources.filter(r=>r.title===s.title);
  if(matches.length===1)return s.title;
  return s.title+' · '+(s.by||'No author/context')+' · S'+(d().sources.findIndex(r=>r.id===s.id)+1)
}
const flash=s=>{$('#feedback').textContent=s}; const action=(name,label,id='',cls='',aria='')=>'<button type="button" data-do="'+esc(name)+'" data-id="'+esc(id)+'" class="'+esc(cls)+'"'+(aria?' aria-label="'+esc(aria)+'"':'')+'>'+esc(label)+'</button>';
function choice(v,s,label=v){return '<option value="'+esc(v)+'"'+(v===s?' selected':'')+'>'+esc(label)+'</option>'}
function field(label,key,val='',type='text',need=false,max=220){let f='<label for="f-'+key+'">'+esc(label)+'</label>';if(type==='area')return f+'<textarea id="f-'+key+'" name="'+key+'" maxlength="'+max+'"'+(need?' required':'')+'>'+esc(val)+'</textarea>';return f+'<input id="f-'+key+'" name="'+key+'" type="'+type+'" maxlength="'+max+'" value="'+esc(val)+'"'+(need?' required':'')+'>'}
function sel(label,key,opts){return '<label for="f-'+key+'">'+esc(label)+'</label><select id="f-'+key+'" name="'+key+'">'+opts+'</select>'}
async function api(path,body){const r=await fetch('/api/books'+path,body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json','X-Notebook-Edit':'1'},body:JSON.stringify(body)});const data=await r.json();if(!r.ok)throw new Error(data.error||('Request failed: '+r.status));return data}
function modal(title,h,save='Save',act){after=document.activeElement;$('#fields').innerHTML='<h2 id="dialog-title">'+esc(title)+'</h2>'+h;$('#error').textContent='';$('#submit').textContent=save;editor=act;box.showModal();let first=box.querySelector('input:not([type=hidden]), select, textarea');(first||$('#cancel')).focus()}
function shut(){box.close();editor=null;if(after?.isConnected)after.focus();else $('#main')?.focus()}
$('#cancel').onclick=shut;box.addEventListener('cancel',e=>{e.preventDefault();if(!busy)shut()});
$('#editor').onsubmit=async e=>{e.preventDefault();if(busy)return;busy=true;$('#submit').disabled=$('#cancel').disabled=true;try{const done=await editor(Object.fromEntries(new FormData(e.target)));if(done!==false)shut()}catch(err){$('#error').textContent=err.message}finally{$('#submit').disabled=$('#cancel').disabled=busy=false}};
async function save(label,fn){let copy=structuredClone(d());fn(copy);const updated=await api('/'+book.id,{rev:book.rev,doc:copy,label});book=updated;const old=find(books,book.id);if(old)Object.assign(old,{title:d().title,rev:book.rev,date:book.date});render();flash('Saved · '+label)}
function setCurrent(id){try{localStorage.setItem('marginsembly.last',id)}catch(_){}}
function selectTab(t){tab=t;render();$('#main')?.focus({preventScroll:true})}
function resetFilters(){q='';sf='';tf='*';rf='';page=0}
function reconcileEvidenceFilters(){
  if(sf&&!src(sf))sf='';
  if(tf!=='*'&&tf!==''&&!theme(tf))tf='*'
}
async function openBook(id){
  const next=await api('/'+id);
  if(next.id!==id)throw Error('The local launcher returned a different notebook.');
  const refocus=document.activeElement?.id==='switch';
  book=next;setCurrent(id);tab='Desk';resetFilters();cols=0;workTheme='';render();
  if(refocus)$('#switch').focus({preventScroll:true})
}
async function switchNotebook(picker,id){
  // The selector names the notebook on screen, including while the next GET is pending.
  picker.value=book.id;
  if(pendingAction||busy||box.open||id===book.id)return;
  pendingAction=true;picker.setAttribute('aria-busy','true');flash('Opening notebook…');
  try{await openBook(id);flash('')}
  catch(err){flash('Could not switch notebooks. The current notebook is still open. '+err.message)}
  finally{picker.removeAttribute('aria-busy');pendingAction=false}
}
async function created(b){books=await api('');await openBook(b.id)}
function openNew(){modal('Start a notebook',field('Notebook title','title','','text',true,140)+field('Research question (optional)','question','','area',false,1200),'Create notebook',async v=>{await created(await api('',{doc:{schema:'org.marginsembly.notebook/1',title:v.title,question:v.question,sources:[],themes:[],cards:[]}}));flash('Notebook created. Add a source to start collecting evidence.')})}
function welcome(){
return '<main id="main" tabindex="-1" class="welcome"><div class="shelf-top"><h1>Your notebooks</h1><p>A notebook holds your sources, evidence and writing.</p></div><div class="shelf-grid"><section class="new-notebook"><h2>Start with a question</h2><p>Give a notebook a title, then record your first source. Notes keep their author and page as you move them into a draft.</p><div class="actions">'+action('newbook','Start a notebook','','primary')+action('import','Import a notebook backup','','text-button')+'</div></section><section class="specimen"><h2>Example notebook</h2><p class="specimen-title">The tool library pilot</p><p class="excerpt">Would later pickup hours make a neighborhood tool library easier to use?</p><p class="muted">Compare a volunteer diary, interviews and an evening trial. All sample material is fictional.</p>'+action('sample','Try a fictional notebook','','text-button')+'</section></div></main>'
}
function nav(){return '<div class="shelfbar"><label for="switch">Notebook</label><select id="switch">'+books.map(b=>choice(b.id,book.id,b.title)).join('')+'</select><div class="book-tools">'+action('newbook','＋ New notebook','','plain')+action('import','Import backup','','plain')+action('backup','Back up notebook','','plain')+'</div></div><nav aria-label="Notebook">'+['Desk','Evidence','Matrix','Draft','Sources','History'].map(t=>'<button data-do="nav" data-id="'+t+'"'+(tab===t?' aria-current="page"':'')+'>'+t+'</button>').join('')+'</nav>'}
function heading(k,title,sub){return '<div class="head"><h1>'+esc(title)+'</h1>'+(sub?'<p class="sub">'+esc(sub)+'</p>':'')+'</div>'}
function sourceKey(id){return 'S'+(d().sources.findIndex(s=>s.id===id)+1)}
function noteCard(c){
 const ss=src(c.source),k=sourceKey(c.source), label=sourceLabel(ss);
 return '<article class="card passage"><div class="citation"><button type="button" class="source-key" data-do="srcnotes" data-id="'+esc(c.source)+'" aria-label="'+esc('Read evidence from '+label)+'">'+k+'</button><span>'+esc(c.locator)+'</span></div><div class="passage-text"><div class="attribution">'+esc(label)+(ss.by && label===ss.title?' <span>· '+esc(ss.by)+'</span>':'')+'</div><p class="body">'+esc(c.body)+'</p><div class="relationship '+c.role.toLowerCase()+'">'+esc(c.role)+' <span>· '+esc(c.kind)+'</span></div><div class="passage-end"><span>'+esc(theme(c.theme)?.title||'Unfiled evidence')+'</span><div>'+action('ecard','Edit',c.id,'plain small')+action('dcard','Remove',c.id,'plain small danger')+'</div></div></div></article>'
}
function desk(){const p=d(),ns=notes(),unfiled=ns.filter(c=>!c.theme).length,choices=p.themes.filter(t=>ns.some(c=>c.theme===t.id));
const paired=choices.find(t=>{const a=ns.filter(c=>c.theme===t.id);return a.some(c=>c.role==='Challenges')&&a.some(c=>c.role==='Supports')});
const chosen=choices.find(t=>t.id===workTheme)||paired||choices[0];
const linked=chosen?ns.filter(c=>c.theme===chosen.id):[],left=linked.find(c=>c.role==='Supports')||linked[0],right=left&&(linked.find(c=>c.id!==left.id&&c.role!==left.role&&c.source!==left.source)||linked.find(c=>c.id!==left.id&&c.source!==left.source)||linked.find(c=>c.id!==left.id)),pair=[left,right].filter(Boolean);
let content='<div class="notebook-head"><h1>'+esc(p.title)+'</h1>'+action('settings','Edit notebook details','','plain small')+'</div>'+(p.question?'<p class="question">'+esc(p.question)+'</p>':'');
let leer=!p.sources.length?'Add a source to record where your evidence came from.':!ns.length?'Record a quotation or observation, including its page or timestamp.':'File evidence under a theme to compare it here.';
content+='<div class="workbench"><div class="reading"><section><div class="reading-head"><h2>Evidence in context</h2>'+((ns.length&&p.sources.length)?action('desk-capture','＋ Capture evidence',chosen?.id||'','primary'):'')+'</div>';
if(chosen){content+='<label class="row-label" for="desk-theme">Read by theme</label><select id="desk-theme">'+choices.map(t=>choice(t.id,chosen.id,t.title)).join('')+'</select><div class="reading-list">'+pair.map(noteCard).join('')+'</div>'+action('theme-notes','View all '+linked.length+' linked '+(linked.length===1?'note':'notes'),chosen.id,'text-button');content+='<div class="draft-excerpt"><h3>Working synthesis</h3><p>'+esc(chosen.draft||'No synthesis written for this section yet.')+'</p>'+action('etheme',chosen.draft?'Edit this section':'Write this section',chosen.id,'text-button')+'</div>'}
else if(ns.length){content+='<p class="empty">Recent unfiled notes. Link a note to a section when you know where it belongs.</p>'+ns.slice(-2).reverse().map(noteCard).join('')+action('etheme','Create a section','','text-button')}else{content+='<p class="empty">'+leer+'</p>'+(!p.sources.length?action('esource','Add source','','primary'):action('desk-capture','Capture evidence','','primary'))}
content+='</section></div><aside class="register" aria-label="Notebook index"><h2>Source register</h2>'+(p.sources.length?'<ol class="source-list">'+p.sources.slice(0,6).map(s=>'<li><span class="ref">'+sourceKey(s.id)+'</span><div>'+action('srcnotes',sourceLabel(s),s.id,'source-link')+(s.by?'<p>'+esc(s.by)+'</p>':'')+'</div></li>').join('')+'</ol>':'<p class="muted">No sources registered.</p>')+action('nav','All sources'+(p.sources.length?' ('+p.sources.length+')':''),'Sources','text-button')+'<h2 class="inbox-title">Unfiled evidence</h2><p class="muted">'+(unfiled===1?'One note is waiting for a section.':unfiled?unfiled+' notes are waiting for a section.':'No notes waiting to be filed.')+'</p>'+(unfiled?action('inbox','Review unfiled evidence','','text-button'):'')+'</aside></div>';return content}

function filtered(){let s=q.trim().toLowerCase();return notes().filter(c=>(!sf||sf===c.source)&&(tf==='*'||tf===c.theme)&&(!rf||rf===c.role)&&(!s||[c.body,c.locator,c.kind,c.role,sourceLabel(src(c.source)),src(c.source).by,theme(c.theme)?.title].join(' ').toLowerCase().includes(s))).reverse()}
function evidenceResults(){let f=filtered(),max=Math.ceil(f.length/40)-1;page=Math.max(0,Math.min(page,max));return '<p role="status" class="muted">'+f.length+' of '+notes().length+' cards'+(f.length>40?' · page '+(page+1)+' of '+(max+1):'')+'</p>'+((f.length?f.slice(page*40,(page+1)*40).map(noteCard).join(''):'<p class="empty">No evidence matches this view. Clear filters or capture a card.</p>'))+(f.length>40?'<div class="actions">'+(page?action('prev','Previous page'):'')+(page<max?action('next','Next page'):'')+'</div>':'')}
function evidence(){return heading('Collection','Evidence','Filter notes by source, theme, or position. Every card keeps its origin and locator.')+'<div class="actions">'+action('ecard','＋ Capture evidence','','primary')+action('intake','Paste from spreadsheet')+action('clear','Clear filters')+'</div><div class="bar"><input id="query" type="search" aria-label="Search evidence" placeholder="Search notes, sources, pages…" value="'+esc(q)+'"><select id="sourceFilter" aria-label="Filter by source">'+choice('',sf,'All sources')+d().sources.map(s=>choice(s.id,sf,sourceLabel(s))).join('')+'</select><select id="themeFilter" aria-label="Filter by theme">'+choice('*',tf,'All themes')+choice('',tf,'Unfiled')+d().themes.map(t=>choice(t.id,tf,t.title)).join('')+'</select><select id="roleFilter" aria-label="Filter by relationship">'+choice('',rf,'All positions')+roles.map(r=>choice(r,rf)).join('')+'</select></div><div id="matches">'+evidenceResults()+'</div>'}
function matrix(){let p=d();cols=Math.max(0,Math.min(cols,Math.max(0,Math.ceil(p.sources.length/6)-1)));let set=p.sources.slice(cols*6,cols*6+6);let counts=new Map();for(const c of notes())counts.set(c.theme+'|'+c.source,1+(counts.get(c.theme+'|'+c.source)||0));return heading('Synthesis','Evidence matrix','Compare themes across sources. Select a count to inspect its evidence; a dash means no card is linked, not that a source disagrees.')+'<div class="actions">'+action('etheme','＋ Add theme','','primary')+action('esource','Add source')+(cols?action('leftcol','Previous sources'):'')+((cols+1)*6<p.sources.length?action('rightcol','Next sources'):'')+'</div>'+(set.length&&p.themes.length?'<p class="table-hint">Scroll the table sideways for more sources.</p><section class="panel scroll" tabindex="0" aria-label="Source comparison table"><p class="table-note">Source columns '+(cols*6+1)+'–'+(cols*6+set.length)+' of '+p.sources.length+'</p><table><caption>Evidence cards per theme and source</caption><thead><tr><th scope="col">Theme</th>'+set.map(s=>'<th scope="col">'+esc(sourceLabel(s))+'</th>').join('')+'</tr></thead><tbody>'+[...p.themes,{id:'',title:'Unfiled'}].map(t=>'<tr><th scope="row">'+esc(t.title)+'</th>'+set.map(s=>{let n=counts.get(t.id+'|'+s.id)||0;return '<td><button data-do="cell" data-id="'+s.id+'|'+t.id+'" class="'+(n?'has':'none')+'" aria-label="'+esc(t.title+' / '+sourceLabel(s)+': '+n+' cards')+'">'+(n||'–')+'</button></td>'}).join('')+'</tr>').join('')+'</tbody></table></section>':'<p class="empty">Add at least one source and one theme to start a matrix.</p>')}
function outline(){return heading('Manuscript','Working draft','Write your own synthesis, compare the supporting and opposing notes, then export your outline with a source key.')+'<div class="actions">'+action('etheme','＋ Add section','','primary')+action('export','Export Markdown')+action('preview','Preview export')+'</div>'+(d().themes.length?d().themes.map((t,i)=>{let cards=notes().filter(c=>c.theme===t.id);return '<section class="panel manuscript"><div class="section-number">'+String(i+1).padStart(2,'0')+'</div><div class="section-copy"><h2>'+esc(t.title)+'</h2><p class="body">'+esc(t.draft||'No synthesis written yet.')+'</p><div class="actions">'+action('etheme','Edit section',t.id)+(i?action('up','Move up',t.id,'small'):'')+((i+1<d().themes.length)?action('down','Move down',t.id,'small'):'')+action('dtheme','Remove section',t.id,'quiet small danger')+'</div><details><summary>'+cards.length+' linked evidence cards</summary>'+cards.map(noteCard).join('')+'</details></div></section>'}).join(''):'<p class="empty">Add a section to start your draft. Each section is also a matrix theme.</p>')}
function sources(){return heading('Collection','Sources','Use materials you already have. URLs are optional and never fetched by the app.')+action('esource','＋ Add source','','primary')+(d().sources.length?d().sources.map(s=>'<article class="card source-entry"><span class="ref">'+sourceKey(s.id)+'</span><div><h3>'+esc(sourceLabel(s))+'</h3><p class="muted">'+esc(s.by||'No author or context entered.')+'</p>'+(s.url?'<p><a target="_blank" rel="noreferrer" href="'+esc(s.url)+'">Open original source ↗</a></p>':'')+'<div class="actions">'+action('srcnotes',notes().filter(c=>c.source===s.id).length+' cards',s.id,'',sourceLabel(s)===s.title?'':'View evidence from '+sourceLabel(s))+action('esource','Edit source',s.id,'',sourceLabel(s)===s.title?'':'Edit source: '+sourceLabel(s))+action('dsource','Remove',s.id,'quiet small danger',sourceLabel(s)===s.title?'':'Remove source: '+sourceLabel(s))+'</div></div></article>').join(''):'<p class="empty">Start with a document title, interview, or log. Add page and time markers on each evidence card.</p>')}
function historyPage(){return heading('Recovery','Version history','Restore any of the last 15 saved versions of this notebook. Restoring creates a new version, so you can undo it.')+'<p>Current version: '+book.rev+'</p><div id="versions"><p>Loading history…</p></div>'}
async function getHistory(){const id=book.id;try{let rows=await api('/'+id+'/history');if(book?.id!==id||tab!=='History')return;$('#versions').innerHTML=rows.length?rows.map(r=>'<article class="card between"><div><strong>Version '+r.rev+'</strong><p class="muted">Before: '+esc(r.label)+' · '+esc(new Date(r.date).toLocaleString())+'</p></div>'+action('restore','Restore version '+r.rev,String(r.rev))+'</article>').join(''):'<p class="empty">Previous versions appear after your first edit.</p>'}catch(e){if(book?.id!==id||tab!=='History')return;$('#versions').innerHTML='<p>Could not read version history. Your saved notes have not been changed.</p>'+action('retryhistory','Try history again');flash(e.message)}}
function render(){if(!book){app.innerHTML=welcome();return}reconcileEvidenceFilters();app.innerHTML='<div class="layout">'+nav()+'<main id="main" class="view-'+tab.toLowerCase()+'" tabindex="-1">'+({Desk:desk,Evidence:evidence,Matrix:matrix,Draft:outline,Sources:sources,History:historyPage}[tab])()+'</main></div>';if(tab==='History')getHistory()}
function editSource(id){let s=src(id)||{title:'',by:'',url:''};modal(id?'Edit source: '+sourceLabel(s):'Add a source',field('Source title','title',s.title,'text',true)+field('Author, date, or context','by',s.by)+field('Original URL (optional)','url',s.url,'url',false,1800),id?'Save source':'Add source',async v=>save(id?'Edit source':'Add source',p=>{if(id)Object.assign(find(p.sources,id),v);else p.sources.push({id:uid(),...v})}))}
function editTheme(id){let t=theme(id)||{title:'',draft:''};modal(id?'Edit section':'Add a theme / section',field('Theme or section title','title',t.title,'text',true)+field('Your synthesis (optional)','draft',t.draft,'area',false,18000),'Save section',async v=>save(id?'Edit section':'Add section',p=>{if(id)Object.assign(find(p.themes,id),v);else p.themes.push({id:uid(),...v})}))}
// New cards opened from the reading desk use its rendered theme, never the Evidence filters.
function editCard(id, defaults){if(!d().sources.length){flash('Add a source first, then capture the evidence that came from it.');editSource('');return}let c=find(notes(),id)||{body:'',locator:'',source:defaults?defaults.source:(sf||d().sources[0].id),theme:defaults?defaults.theme:(tf==='*'?'':tf),role:'Context',kind:'Paraphrase'};modal(id?'Edit evidence':'Capture evidence',sel('Source','source',d().sources.map(s=>choice(s.id,c.source,sourceLabel(s))).join(''))+field('Page, heading, or timestamp','locator',c.locator,'text',true,300)+sel('Evidence type','kind',kinds.map(k=>choice(k,c.kind)).join(''))+field('Evidence text','body',c.body,'area',true,7000)+sel('Theme / section','theme',choice('',c.theme,'Unfiled')+d().themes.map(t=>choice(t.id,c.theme,t.title)).join(''))+sel('Relationship to theme','role',roles.map(r=>choice(r,c.role)).join('')),id?'Save evidence':'Capture card',async v=>save(id?'Edit evidence':'Capture evidence',p=>{if(id)Object.assign(find(p.cards,id),v);else p.cards.push({id:uid(),...v})}))}
function download(data,type,file){let u=URL.createObjectURL(new Blob([data],{type})),a=document.createElement('a');a.href=u;a.download=file;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)}
function basename(title){return title.replace(/[^A-Za-z0-9_-]+/g,'-').replace(/^-|-$/g,'').slice(0,90)||'research-notebook'}
function applySnapshot(s){
  if(book.id!==s.id||book.rev>s.rev)throw Error('Notebook changed during export. Try again.');
  if(book.rev===s.rev)return;
  book={id:s.id,rev:s.rev,date:s.date,doc:s.doc};
  const old=find(books,s.id);if(old)Object.assign(old,{title:s.doc.title,rev:s.rev,date:s.date});
  render()
}
async function latestExport(id,format){
  const snap=await api('/'+id+(format==='markdown'?'/export':''));
  if(snap.id!==id||!Number.isInteger(snap.rev)||!snap.doc||typeof snap.doc.title!=='string'||(format==='markdown'&&typeof snap.markdown!=='string'))throw Error('Could not verify the current notebook. No file downloaded.');
  return snap;
}
function previewCaption(s){return 'Saved version '+s.rev+' · '+s.doc.title+'. Includes unfiled evidence in a separate section. We check this version again before downloading.'}
function finishExport(s,format,previousVersion){
  const filename=basename(s.doc.title)+'-v'+s.rev+(format==='markdown'?'.md':'.marginsembly.json');
  download(format==='markdown'?s.markdown:JSON.stringify(s.doc),format==='markdown'?'text/markdown':'application/json',filename);
  flash((format==='markdown'?'Markdown exported':'Notebook backup downloaded')+' · saved version '+s.rev+(s.rev!==previousVersion?' (includes newer saved changes).':'.')+(format==='backup'?' History stays on this computer.':''));
}
async function exportNotebook(mode){
  if(box.open)throw Error('Save or cancel the open editor before exporting. Unsaved input is not included.');
  const id=book.id,rev=book.rev;
  flash('Reading the latest saved version…');
  let snapshot=await latestExport(id,mode==='backup'?'backup':'markdown');
  if(box.open)throw Error('Save or cancel the open editor before exporting. No file downloaded.');
  applySnapshot(snapshot);
  if(mode!=='preview'){finishExport(snapshot,mode==='backup'?'backup':'markdown',rev);return}
  flash('');
  return modal('Export preview','<p id="previewCaption" class="muted">'+esc(previewCaption(snapshot))+'</p><pre id="previewText" class="export">'+esc(snapshot.markdown)+'</pre>','Download Markdown',async()=>{
    const current=await latestExport(id,'markdown');
    applySnapshot(current);
    if(current.rev!==snapshot.rev){
      snapshot=current;
      $('#previewCaption').textContent='Updated from another tab. Review the new preview, then click Download Markdown again. '+previewCaption(current);
      $('#previewText').textContent=current.markdown;
      return false
    }
    finishExport(current,'markdown',rev)
  })
}
function setFilters(s,t){resetFilters();sf=s;tf=t;selectTab('Evidence')}
async function handle(a,id){
 if(a==='retryboot')return boot();if(a==='retryhistory')return getHistory();
 if(a==='newbook')return openNew();if(a==='sample')return created(await api('',{example:true}));if(a==='import')return $('#importer').click();
 if(a==='nav')return selectTab(id);if(a==='matrix')return selectTab('Matrix');if(a==='draft')return selectTab('Draft');
 if(a==='esource')return editSource(id);if(a==='etheme')return editTheme(id);if(a==='ecard')return editCard(id);if(a==='desk-capture')return editCard('',{source:d().sources[0].id,theme:id});
 if(a==='intake'){
   let body='<p>Paste a header and up to 250 rows from a spreadsheet. Required columns: <strong>source, locator, evidence</strong>. Optional: author, theme, kind, role. Existing cards are deduplicated.</p>'+field('Tab-separated notes','text','','area',true,200000)+'<p id="intakeHint" class="muted">Preview before importing. Existing records are never overwritten.</p>';
   let original=null,revision=book.rev;
   return modal('Import spreadsheet notes',body,'Preview import',async v=>{
     if(original!==v.text){
       let st=await api('/'+book.id+'/intake',{rev:revision,text:v.text});original=v.text;
       let el=$('#intakeHint');el.innerHTML='<strong>'+st.cards+' new cards · '+st.sources+' new sources · '+st.themes+' new themes</strong><br>'+st.duplicates+' duplicate rows skipped.'+(st.first.length?'<ul>'+st.first.map(x=>'<li>'+esc(x[0])+' ('+esc(x[1])+')</li>').join('')+'</ul>':'');
       $('#submit').textContent=st.cards?'Import '+st.cards+' cards':'Finish (no changes)';return false
     }
     book=await api('/'+book.id+'/intake',{rev:revision,text:v.text,apply:true});resetFilters();render();flash('Spreadsheet import finished.')
   })
 }
 if(a==='settings')return modal('Notebook details',field('Notebook title','title',d().title,'text',true,140)+field('Research question','question',d().question,'area',false,1200),'Save details',v=>save('Edit details',p=>Object.assign(p,v)));
 if(a==='theme-notes')return setFilters('',id);if(a==='inbox')return setFilters('','');if(a==='srcnotes')return setFilters(id,'*');if(a==='cell'){const [s,t]=id.split('|');return setFilters(s,t)}
 if(a==='clear'){resetFilters();return render()}if(['prev','next'].includes(a)){page+=a==='next'?1:-1;return render()}if(['leftcol','rightcol'].includes(a)){cols+=a==='rightcol'?1:-1;return render()}
 if(['backup','export','preview'].includes(a))return exportNotebook(a);
 if(a==='up'||a==='down')return save('Reorder sections',p=>{let i=p.themes.findIndex(t=>t.id===id),j=i+(a==='up'?-1:1);if(j<0||j>=p.themes.length)return;[p.themes[i],p.themes[j]]=[p.themes[j],p.themes[i]]});
 if(a==='dsource'&&notes().some(c=>c.source===id)){flash('This source is still cited. Reassign or remove its evidence cards first.');return}
 if(['dcard','dtheme','dsource'].includes(a)){const info={dcard:['evidence card','cards'],dtheme:['section','themes'],dsource:['source','sources']}[a];return modal('Remove this '+info[0]+'?','<p>'+(a==='dtheme'?'Linked evidence will move to Unfiled; the section draft will be removed.':'This record will be removed from the current notebook.')+' You can recover the previous version in History.</p>','Remove '+info[0],()=>save('Remove '+info[0],p=>{p[info[1]]=p[info[1]].filter(x=>x.id!==id);if(a==='dtheme')p.cards.forEach(c=>{if(c.theme===id)c.theme=''})}))}
 if(a==='restore')return modal('Restore version '+id+'?','<p>Your current version will remain in history. Only this notebook is affected.</p>','Restore',async()=>{book=await api('/'+book.id+'/restore',{rev:book.rev,target:Number(id)});books=await api('');resetFilters();render();flash('Restored version '+id+' as version '+book.rev+'.')})
}
app.addEventListener('click',async e=>{let b=e.target.closest('[data-do]');if(!b||busy||pendingAction||box.open)return;pendingAction=true;flash('');try{await handle(b.dataset.do,b.dataset.id||'')}catch(err){flash((['backup','export','preview'].includes(b.dataset.do)?'Export failed. No file downloaded. ':'')+err.message)}finally{pendingAction=false}});
app.addEventListener('input',e=>{if(e.target.id==='query'){q=e.target.value;page=0;$('#matches').innerHTML=evidenceResults()}});
app.addEventListener('change',async e=>{const v=e.target.value;try{if(e.target.id==='desk-theme'){workTheme=v;render();$('#desk-theme')?.focus();return}if(e.target.id==='switch')return await switchNotebook(e.target,v);if(e.target.id==='sourceFilter')sf=v;else if(e.target.id==='themeFilter')tf=v;else if(e.target.id==='roleFilter')rf=v;else return;page=0;$('#matches').innerHTML=evidenceResults()}catch(err){flash(err.message)}});
$('#importer').onchange=async e=>{let f=e.target.files[0];e.target.value='';if(!f)return;if(pendingAction||box.open){flash('Finish the current action, then import the backup.');return}pendingAction=true;try{if(f.size>2065536)throw Error('Backup exceeds the 2 MB import limit.');let data=JSON.parse(await f.text());if(!data||data.schema!=='org.marginsembly.notebook/1')throw Error('Not a supported Marginsembly backup.');modal('Import a separate notebook','<p><strong>'+esc(data.title)+'</strong></p><p>No existing notebook will be overwritten. History is not included in portable backups.</p>','Import copy',async()=>{await created(await api('',{doc:data}));flash('Imported as a separate notebook.')})}catch(err){flash(err.message)}finally{pendingAction=false}};
async function boot(){try{books=await api('');let last;try{last=localStorage.getItem('marginsembly.last')}catch(_){}if(books.length)await openBook((find(books,last)||books[0]).id);else render()}catch(err){app.innerHTML='<main id="main" tabindex="-1" class="welcome"><h1>Could not open your notebooks</h1><p>Check that the local launcher is running, then try again. No notebook was changed.</p>'+action('retryboot','Try again','','primary')+'</main>';flash(err.message)}}
boot();
