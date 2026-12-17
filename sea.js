'use strict'
const $ = s => document.querySelector(s)
const all = s => Array.from(document.querySelectorAll(s))
const zh = () => document.documentElement.lang === 'zh-CN'
const t = (en, cn) => zh() ? cn : en
const media = matchMedia('(prefers-reduced-motion: reduce)')
const hero = $('.hero'), veil = $('#veil'), motion = $('#motion')
const film = $('#film'), movie = $('#movie'), menu = $('#menu')
const hash = () => location.hash.slice(1)
const home = () => !hash() || hash() === 'home'
const pressed = (el, value) => el.setAttribute('aria-pressed',String(value))
const auto = !media.matches && !navigator.connection?.saveData &&
    !['slow-2g','2g','3g'].includes(navigator.connection?.effectiveType)
let onscreen = false, manual = false, done = false, wants = auto
function motionLabel(){
  motion.classList.toggle('running', !veil.paused)
  motion.setAttribute('aria-label', veil.paused ? t('Play background','播放背景') : t('Pause background','暂停背景'))
}
function poster(){
  veil.classList.remove('show')
  veil.pause()
  wants = false
  motionLabel()
}
function sync(){
  if (!onscreen || document.hidden || film.open || !movie.paused || !wants) {
    veil.pause()
    return
  }
  if (!veil.hasAttribute('src')) veil.src = 'assets/motion.mp4'
  if (veil.ended || done) {veil.currentTime = 0; done = false}
  veil.muted = true
  veil.play().catch(err => {if (err.name !== 'AbortError') poster()})
}
veil.onplaying = () => {veil.classList.add('show'); motionLabel()}
veil.onpause = motionLabel
veil.ontimeupdate = () => {
  $('.elapsed').style.strokeDashoffset = 100 - 10 * veil.currentTime
  if (veil.currentTime > 9.1) veil.classList.remove('show')
}
veil.onended = () => {done=true; poster()}
veil.onerror = () => {poster(); motion.hidden = true}
motion.hidden = false
motion.onclick = () => {
  manual = true
  wants = veil.paused
  sync()
}
media.onchange = () => {if(media.matches) poster()}
new IntersectionObserver(entries => {
  onscreen = entries[0].isIntersecting
  if (!manual && !veil.hasAttribute('src') && !home() && scrollY===0) return
  sync()
},{threshold:0}).observe(hero)
document.addEventListener('visibilitychange',sync)
window.addEventListener('pagehide',()=>{movie.pause();veil.pause()})

function nav(open){
  menu.setAttribute('aria-expanded',String(open))
  $('#nav').classList.toggle('open',open)
}
menu.onclick = () => {
  nav(!$('#nav').classList.contains('open'))
  if ($('#nav').classList.contains('open')) $('#nav a').focus({preventScroll:true})
}
document.addEventListener('click',e=>{if(!menu.contains(e.target)) nav(false)})
document.addEventListener('keydown',e=>{
  if(e.key==='Escape' && $('#nav').classList.contains('open')){nav(false);menu.focus()}
})
let from = $('.watch')
function enter(play){
  veil.pause()
  if (!film.open) film.showModal()
  if (!movie.hasAttribute('src')) movie.src = 'assets/night-web.mp4'
  if (play) movie.play().catch(()=>{if (movie.error) $('#error').hidden=false})
}
movie.onerror = ()=>$('#error').hidden=false
movie.onplay = ()=>{if(!film.open) movie.pause(); veil.pause()}
function exit(){
  movie.pause()
  if(film.open) film.close()
  if(!from.getClientRects().length) from = menu
  from.focus({preventScroll:true})
  sync()
}
function dismiss(){
  exit()
  if(history.state?.film) history.back()
  else history.replaceState(null,'',location.pathname+location.search)
}
film.addEventListener('cancel',e=>{e.preventDefault();dismiss()})
$('#close').onclick = dismiss
film.onclick=e=>{if(e.target===film){
  const r=film.getBoundingClientRect()
  if(e.clientX<r.left || e.clientX>r.right || e.clientY<r.top || e.clientY>r.bottom) dismiss()
}}
for (const a of all('a[href="#film"]')) a.onclick=e=>{
  if(e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return
  e.preventDefault()
  from = a
  history.pushState({film:true},'','#film')
  enter(true)
}
function route(){
  if(hash()==='film'){if(!film.open) enter(false);return}
  if(film.open) exit()
  const target=document.getElementById(hash())
  if(target?.tagName==='DETAILS'){
    target.open=true
    target.scrollIntoView()
  }
  if(home()) sync()
}
window.addEventListener('hashchange',route)
route()

// Each still occupies the same frame. Never expose a partially loaded image.
const choices = all('.choices button'), views = all('.view img')
let selection=0,request=0
async function pick(i){
  const token = ++request
  const next=views[i]
  next.loading='eager'
  try {await next.decode()} catch {return}
  if(token!==request || selection===i) return
  views.forEach((im,j)=>{
    im.hidden=false
    im.style.zIndex=j===i?'2':j===selection?'1':'0'
    im.style.opacity=j===selection?'1':'0'
    im.setAttribute('aria-hidden',String(i!==j))
    pressed(choices[j],i===j)
    all('#captions p')[j].hidden=i!==j
  })
  next.getBoundingClientRect()
  next.style.opacity='1'
  selection=i
}
choices.forEach((button,i)=>{
  button.onclick=()=>pick(i)
  button.onkeydown=e=>{
    if(!['ArrowRight','ArrowLeft','Home','End'].includes(e.key)) return
    e.preventDefault()
    const dest=e.key==='Home'?0:e.key==='End'?2:(i+(e.key==='ArrowRight'?1:2))%3
    choices[dest].focus({preventScroll:true})
    pick(dest)
  }
})

const handle=$('#handle')
let undone=false
function split(n,undo=false){
  undone=undo
  handle.value=n
  $('.split').style.setProperty('--cut',n+'%')
  handle.setAttribute('aria-valuetext',t('Before '+n+'%, after '+(100-n)+'%','原版 '+n+'%，修改版 '+(100-n)+'%'))
  all('[data-value]').forEach(b=>pressed(b,Number(b.dataset.value)===Number(n)))
  pressed($('#undo'),undo)
  $('#undo').firstChild.textContent=undo?'✓　':'↶　'
}
handle.oninput=()=>split(handle.valueAsNumber)
// Reserve vertical swipes for the browser. Touch taps work anywhere in the frame.
let touch
function cutAt(x){
  const r=handle.getBoundingClientRect()
  split(Math.max(0,Math.min(100,Math.round((x-r.left)*100/r.width))))
}
handle.addEventListener('pointerdown',e=>{
  if(e.pointerType!=='touch' || !e.isPrimary) return
  e.preventDefault()
  touch={id:e.pointerId,x:e.clientX,y:e.clientY}
})
handle.addEventListener('pointermove',e=>{
  if(touch?.id!==e.pointerId) return
  const dx=Math.abs(e.clientX-touch.x),dy=Math.abs(e.clientY-touch.y)
  if(!touch.dragging && dy>dx && dy>5){touch=null;return}
  if(dx>5 || touch.dragging){touch.dragging=true;cutAt(e.clientX)}
})
handle.addEventListener('pointerup',e=>{
  if(touch?.id===e.pointerId){cutAt(e.clientX);touch=null}
})
handle.onpointercancel=()=>{touch=null}
all('[data-value]').forEach(b=>b.onclick=()=>split(+b.dataset.value))
$('#undo').onclick=()=>split(100,true)
split(50)
$('#copy').onclick=async()=>{
  const s=$('#prompt')
  try{
    await navigator.clipboard.writeText(s.querySelector(t('.en','.zh')).textContent)
    $('#feedback').textContent=t('Copied','已复制')
  } catch{
    s.focus()
    const range=document.createRange()
    range.selectNodeContents(s.querySelector(t('.en','.zh')))
    const sel=getSelection()
    sel.removeAllRanges()
    sel.addRange(range)
    $('#feedback').textContent=t('Select the text and copy manually.','请选中文字手动复制。')
  }
}

function language(cn){
  const current=document.activeElement.closest('section') || hero
  const y=current.getBoundingClientRect().top
  document.documentElement.lang=cn?'zh-CN':'en'
  for(const key of ['alt','aria-label']){
    all('[data-en-'+key+']').forEach(n=>n.setAttribute(key,n.getAttribute('data-'+t('en','zh')+'-'+key)))
  }
  all('.locale,.secondLang').forEach(a=>a.href=t('zh.html','index.html')+a.hash)
  document.title='StillSea — '+$('.motto').innerText.trim()
  $('meta[name=description]').content=$('.intro').innerText.trim()
  $('meta[property="og:title"]').content=document.title
  $('meta[property="og:description"]').content=$('meta[name=description]').content
  const canonical=$('link[rel=canonical]')
  const hosted=canonical.getAttribute('href').startsWith('https://')
  const path=cn?'zh.html':hosted?'./':'index.html'
  canonical.href=new URL(path,canonical.href).href
  $('meta[property="og:url"]').content=canonical.href
  $('#feedback').textContent=''
  motionLabel()
  split(handle.valueAsNumber,undone)
  if(!film.open) scrollBy(0,current.getBoundingClientRect().top-y)
}
function toggleLanguage(e){
  if(e.ctrlKey||e.metaKey||e.shiftKey)return
  e.preventDefault()
  history.replaceState(history.state,'',t('zh.html','index.html')+location.search+location.hash)
  language(!zh())
}
all('.locale,.secondLang').forEach(a=>a.onclick=toggleLanguage)

window.addEventListener('popstate',()=>{
  if (location.pathname.endsWith('/zh.html') !== zh()) {
    history.replaceState(history.state,'',t('index.html','zh.html')+location.search+location.hash)
  }
  route()
})
