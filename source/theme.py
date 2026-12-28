import os,re,shutil,colorsys,glob
from PIL import Image
H=os.path.expanduser('~'); D=H+'/.themes/Sarovar'; N='/usr/share/themes/Nordic'
shutil.rmtree(D,ignore_errors=True); os.makedirs(D)
# deep ink with a breath of teal: no shade is allowed to turn mint or sage
def tone(r,g,b):
    h,l,s=colorsys.rgb_to_hls(r/255,g/255,b/255); d=h*360
    if s<.03 or not 95<=d<=225: return r,g,b
    if l<.34: h,s,l=187/360,min(s*.80,.56),l*.76 if l<.14 else .1064+(l-.14)*.62
    elif l<.62: h,s,l=184/360,s*.52,l*.90
    else: h,s=(176 if l<.9 else 150)/360,s*(.50 if l<.9 else .6)
    return tuple(round(x*255) for x in colorsys.hls_to_rgb(h,l,s))
def conv(r,g,b):
    h,l,s=colorsys.rgb_to_hls(r/255,g/255,b/255); hd=h*360
    if s<.02 and (l<.02 or l>.93): return (r,g,b)
    if s<.06 or (195<=hd<=235 and s<.30) or (s<.30 and l<.35 and 170<hd<260):      # neutrals
        if l<.45: l2=max(.03,.055+(l-.165)*.57); h2,s2=176/360,.55
        elif l<.68: l2,h2,s2=l*1.02,165/360,.18
        else: l2,h2,s2=min(.97,l+.03),140/360,.16
    elif 160<=hd<=235: h2,s2,l2=24/360,.45,min(.80,l*.80 if l>.4 else l)              # accents -> copper
    else: return (r,g,b)
    return tone(*(round(x*255) for x in colorsys.hls_to_rgb(h2,l2,s2)))
def css(t):
    def hx(m):
        s=m[1]; s=''.join(c*2 for c in s) if len(s)==3 else s
        return '#%02x%02x%02x'%conv(*(int(s[i:i+2],16) for i in(0,2,4)))
    t=re.sub(r'#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b(?![\w-]*\s*[{,])',hx,t)
    return re.sub(r'rgba?\((\d+), ?(\d+), ?(\d+)',lambda m:m[0].split('(')[0]+'(%d, %d, %d'%conv(int(m[1]),int(m[2]),int(m[3])),t)
# ---------- GTK 3 / 4
shutil.copytree(N+'/assets',D+'/assets')
for f in glob.glob(D+'/assets/**/*.png',recursive=True):
    im=Image.open(f).convert('RGBA'); c={}
    im.putdata([c.setdefault(p,conv(*p[:3])+(p[3],)) if p[3] else p for p in im.getdata()]); im.save(f)
for f in glob.glob(D+'/assets/**/*.svg',recursive=True): t=open(f).read(); open(f,'w').write(css(t))
# window buttons: a copper ring with the usual sign inside, so each one says what it does
SIGN={'min':'M5.6 9h6.8','max':'M6.5 6.5h5v5h-5z','res':'M7.5 5.5h5v5M5.5 7.5h5v5h-5z','close':'M6.3 6.3l5.4 5.4M11.7 6.3l-5.4 5.4'}
def button(k,state,fill,ring,sign): open(f'{D}/assets/sv-{k}{state}.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18"><circle cx="9" cy="9" r="7.6" style="fill:{fill};stroke:{ring};" stroke-width="1.1"/><path d="{SIGN[k]}" style="fill:none;stroke:{sign};" stroke-width="{1 if k=='res' else 1.35}" stroke-linecap="round" stroke-linejoin="round"/></svg>')
for k in('min','max','res'): button(k,'','none','#dca27a','#f3c9a6'); button(k,'-h','#dca27a','#dca27a','#1d120a'); button(k,'-off','none','#4b5b5d','#788a8c')
button('close','','#dca27a','#dca27a','#1d120a'); button('close','-h','#f2aeb5','#f2aeb5','#3a0f18'); button('close','-off','none','#4b5b5d','#788a8c')
OVR='''
/* ===== Sarovar ===== */
.titlebar:not(headerbar), .titlebar, headerbar {
  background-color: #0b1b1e; background-image: linear-gradient(to bottom, #0d2124, #0a1a1c);
  border-bottom: 1px solid rgba(182,207,206,.14); color: #edf2f0; box-shadow: none; }
.titlebar:not(headerbar):backdrop, .titlebar:backdrop, headerbar:backdrop { background-image: none; background-color: #0a181a; color: #97a8a7; }
.titlebar .title, headerbar .title { font-family: "URW Gothic"; font-weight: normal; }
.default-decoration.titlebar, headerbar.default-decoration { min-height: 34px; padding: 2px 10px; }
.background:not(.tiled):not(.maximized) .titlebar, .ssd .titlebar { border-radius: 12px 12px 0 0; }
.maximized .titlebar, .tiled .titlebar { border-radius: 0; }
decoration, .ssd decoration, .csd decoration { border-radius: 12px 12px 0 0; }
.maximized decoration, .tiled decoration, .fullscreen decoration { border-radius: 0; }
decoration { box-shadow: 0 8px 26px rgba(0,0,0,.55), 0 0 0 1px rgba(220,162,122,.50); }
decoration:backdrop { box-shadow: 0 6px 18px rgba(0,0,0,.45), 0 0 0 1px rgba(182,207,206,.14); }
.ssd decoration, .ssd decoration:backdrop { box-shadow: none; }
.nemo-window toolbar button:checked, .nemo-window .primary-toolbar button:checked, .nemo-window toolbar .linked button:checked, .nemo-window .primary-toolbar .linked button:checked, .nemo-window statusbar button:checked, .nemo-window button:checked { background-image: none; background-color: rgba(220,162,122,.24); border-color: rgba(220,162,122,.45); color: #ffffff; }
.nemo-window button:checked label, .nemo-window button:checked image { color: #ffffff; }
button.titlebutton, .titlebar button.titlebutton, headerbar button.titlebutton {
  background: none; border: none; box-shadow: none; padding: 0; margin: 0 1px; min-width: 22px; min-height: 22px;
  background-repeat: no-repeat; background-position: center; background-size: 18px 18px; }
button.titlebutton image, headerbar button.titlebutton * { color: transparent; -gtk-icon-shadow: none; }
button.titlebutton.minimize, .titlebar button.titlebutton.minimize, headerbar button.titlebutton.minimize { background-image: url("../assets/sv-min.svg"); }
button.titlebutton.minimize:backdrop, .titlebar button.titlebutton.minimize:backdrop, headerbar button.titlebutton.minimize:backdrop { background-image: url("../assets/sv-min-off.svg"); }
button.titlebutton.minimize:hover, .titlebar button.titlebutton.minimize:hover, headerbar button.titlebutton.minimize:hover { background-image: url("../assets/sv-min-h.svg"); }
button.titlebutton.minimize:active, .titlebar button.titlebutton.minimize:active, headerbar button.titlebutton.minimize:active { background-image: url("../assets/sv-min-h.svg"); }
button.titlebutton.maximize, .titlebar button.titlebutton.maximize, headerbar button.titlebutton.maximize { background-image: url("../assets/sv-max.svg"); }
button.titlebutton.maximize:backdrop, .titlebar button.titlebutton.maximize:backdrop, headerbar button.titlebutton.maximize:backdrop { background-image: url("../assets/sv-max-off.svg"); }
button.titlebutton.maximize:hover, .titlebar button.titlebutton.maximize:hover, headerbar button.titlebutton.maximize:hover { background-image: url("../assets/sv-max-h.svg"); }
button.titlebutton.maximize:active, .titlebar button.titlebutton.maximize:active, headerbar button.titlebutton.maximize:active { background-image: url("../assets/sv-max-h.svg"); }
button.titlebutton.close, .titlebar button.titlebutton.close, headerbar button.titlebutton.close { background-image: url("../assets/sv-close.svg"); }
button.titlebutton.close:backdrop, .titlebar button.titlebutton.close:backdrop, headerbar button.titlebutton.close:backdrop { background-image: url("../assets/sv-close-off.svg"); }
button.titlebutton.close:hover, .titlebar button.titlebutton.close:hover, headerbar button.titlebutton.close:hover { background-image: url("../assets/sv-close-h.svg"); }
button.titlebutton.close:active, .titlebar button.titlebutton.close:active, headerbar button.titlebutton.close:active { background-image: url("../assets/sv-close-h.svg"); }
.maximized button.titlebutton.maximize, .maximized .titlebar button.titlebutton.maximize, .maximized headerbar button.titlebutton.maximize { background-image: url("../assets/sv-res.svg"); }
.maximized button.titlebutton.maximize:backdrop, .maximized .titlebar button.titlebutton.maximize:backdrop, .maximized headerbar button.titlebutton.maximize:backdrop { background-image: url("../assets/sv-res-off.svg"); }
.maximized button.titlebutton.maximize:hover, .maximized .titlebar button.titlebutton.maximize:hover, .maximized headerbar button.titlebutton.maximize:hover { background-image: url("../assets/sv-res-h.svg"); }
.maximized button.titlebutton.maximize:active, .maximized .titlebar button.titlebutton.maximize:active, .maximized headerbar button.titlebutton.maximize:active { background-image: url("../assets/sv-res-h.svg"); }
.nemo-window .sidebar, .nemo-window .sidebar .view, .nemo-window .places-treeview { background-color: #051113; color: #b0bdbc; }
.nemo-window .sidebar .view:selected, .nemo-window .places-treeview:selected { background-color: rgba(220,162,122,.22); color: #ffffff; }
.nemo-window .nemo-window-pane .view, .nemo-window .view { background-color: #071517; }
.nemo-window .nemo-window-pane .view:selected, .nemo-window iconview:selected { background-color: rgba(220,162,122,.30); color: #fff; border-radius: 10px; }
.nemo-desktop-window, .nemo-desktop.nemo-canvas-item { background-color: transparent; color: #edf2f0; text-shadow: 0 1px 3px rgba(0,0,0,.8); }
/* ---- Files: rounder shapes and more room ---- */
.nemo-window.background { background-color: #0a191b; }
.nemo-window menubar { padding: 3px 8px 0; background-color: #0a191b; }
.nemo-window menubar > menuitem { padding: 5px 9px; border-radius: 8px; }
.nemo-window toolbar.primary-toolbar { padding: 7px 10px 9px; background-image: none; background-color: #0a191b; border: none; box-shadow: none; }
.nemo-window toolbar.primary-toolbar button { min-height: 24px; min-width: 24px; padding: 4px 7px; margin: 0 2px; border-radius: 10px; border: 1px solid transparent; background-image: none; background-color: transparent; box-shadow: none; }
.nemo-window toolbar.primary-toolbar button:hover { background-color: rgba(160,194,192,.13); }
.nemo-window toolbar.primary-toolbar button:hover, .nemo-window toolbar.primary-toolbar button:hover label, .nemo-window toolbar.primary-toolbar button:hover image, .nemo-window toolbar.primary-toolbar button:focus, .nemo-window toolbar.primary-toolbar button:focus label { color: #ffffff; }
.nemo-window toolbar.primary-toolbar .path-bar button:hover:not(:checked) { background-color: rgba(220,162,122,.16); border-color: rgba(220,162,122,.30); }
.nemo-window toolbar.primary-toolbar button:active { background-color: rgba(160,194,192,.22); }
.nemo-window toolbar.primary-toolbar button:checked { background-color: rgba(220,162,122,.24); border-color: rgba(220,162,122,.40); }
.nemo-window toolbar.primary-toolbar button:disabled { opacity: .45; background-color: transparent; }
.nemo-window toolbar.primary-toolbar .path-bar button, .nemo-window toolbar.primary-toolbar .linked button { margin: 0 1px; padding: 4px 11px; border-radius: 10px; }
.nemo-window toolbar.primary-toolbar entry, .nemo-window .nemo-window-pane entry { min-height: 32px; border-radius: 11px; padding: 0 12px; }
.nemo-window .sidebar, .nemo-window .sidebar .view, .nemo-window .places-treeview { background-color: #061315; color: #bac7c6; }
.nemo-window .sidebar { padding: 6px 0; border: none; }
.nemo-window .places-treeview { -GtkTreeView-vertical-separator: 12; -GtkTreeView-horizontal-separator: 5; -NemoPlacesTreeView-disk-full-bg-color: #172f32; -NemoPlacesTreeView-disk-full-fg-color: #dca27a; -NemoPlacesTreeView-disk-full-bar-radius: 2; -NemoPlacesTreeView-disk-full-bar-width: 3; }
.nemo-window .places-treeview .view.cell:hover, .nemo-window .places-treeview.view:hover { background-color: rgba(160,194,192,.09); border-radius: 0; }
.nemo-window .places-treeview .view.cell:selected, .nemo-window .places-treeview.view:selected, .nemo-window .sidebar .view:selected { background-image: none; background-color: rgba(220,162,122,.24); color: #ffffff; border-radius: 0; }
.nemo-window grid > paned > separator { min-width: 1px; background-image: image(rgba(182,207,206,.10)); background-color: transparent; }
.nemo-window .nemo-window-pane notebook, .nemo-window .nemo-window-pane notebook > stack { border: none; background-color: #071517; }
.nemo-window .nemo-window-pane .view:selected, .nemo-window iconview:selected { background-color: rgba(220,162,122,.28); border-radius: 12px; }
.nemo-window .nemo-window-pane treeview.view { -GtkTreeView-vertical-separator: 9; -GtkTreeView-horizontal-separator: 10; }
.nemo-window .nemo-window-pane treeview.view:hover { background-color: rgba(160,194,192,.07); }
.nemo-window .nemo-window-pane treeview.view:selected { background-color: rgba(220,162,122,.26); border-radius: 0; }
.nemo-window .nemo-window-pane treeview.view header button { padding: 7px 10px; background-image: none; background-color: #0a191b; border: none; border-bottom: 1px solid rgba(182,207,206,.12); color: #a7b5b4; font-weight: 500; }
.nemo-window .nemo-window-pane .view.rubberband, .nemo-window .nemo-window-pane rubberband { border-radius: 6px; border: 1px solid rgba(220,162,122,.8); background-color: rgba(220,162,122,.16); }
.nemo-window .nemo-window-pane widget.entry { border-radius: 9px; padding: 6px; }
.nemo-window box.toolbar { padding: 2px 8px; background-image: none; background-color: #0a191b; border-top: 1px solid rgba(182,207,206,.08); color: #a7b5b4; }
.nemo-window box.toolbar button { border-radius: 9px; padding: 3px 7px; margin: 0 2px; border: 1px solid transparent; background-image: none; background-color: transparent; box-shadow: none; }
.nemo-window box.toolbar button:hover { background-color: rgba(160,194,192,.13); }
.nemo-window box.toolbar button:checked { background-color: rgba(220,162,122,.24); border-color: rgba(220,162,122,.40); }
.nemo-window notebook header.top { background-color: #0a191b; border: none; padding: 0 8px 6px; }
.nemo-window notebook header.top tab { border-radius: 10px; padding: 5px 12px; margin: 0 2px; border: none; box-shadow: none; background-image: none; }
.nemo-window notebook header.top tab:checked { background-color: rgba(220,162,122,.22); color: #fff; }
.nemo-window scrollbar { background-color: transparent; border: none; }
.nemo-window scrollbar slider { min-width: 6px; min-height: 36px; border-radius: 8px; border: 3px solid transparent; background-color: rgba(182,207,206,.28); background-clip: padding-box; }
.nemo-window scrollbar slider:hover { background-color: rgba(220,162,122,.70); }
.nemo-window box.toolbar statusbar, .nemo-window box.toolbar statusbar frame, .nemo-window box.toolbar statusbar frame > border { padding: 0; margin: 0; border: none; background-color: transparent; background-image: none; box-shadow: none; }
/* desktop icons sit in a Nemo window too: keep that layer see-through so the wallpaper shows */
.nemo-desktop-window, .nemo-desktop-window.background, .nemo-window.nemo-desktop-window.background, .nemo-window .nemo-window-pane .nemo-desktop, .nemo-window .nemo-window-pane .nemo-desktop.view, .nemo-desktop-window .nemo-window-pane .view, .nemo-desktop-window .nemo-window-pane notebook, .nemo-desktop-window .nemo-window-pane notebook > stack { background-color: transparent; background-image: none; }
'''
for v in('gtk-3.0','gtk-4.0'):
    os.makedirs(f'{D}/{v}')
    for f in('gtk.css','gtk-dark.css'):
        t=css(open(f'{N}/{v}/{f}').read())
        open(f'{D}/{v}/{f}','w').write(t+(OVR+open(os.path.dirname(os.path.realpath(__file__))+'/dialogs.css').read() if v=='gtk-3.0' else ''))
shutil.copytree(N+'/gtk-2.0',D+'/gtk-2.0')
for f in glob.glob(D+'/gtk-2.0/**/*rc*',recursive=True)+glob.glob(D+'/gtk-2.0/**/*.rc',recursive=True):
    if os.path.isfile(f): t=open(f).read(); open(f,'w').write(css(t))
# lock screen: the stock lock screen styles, then ours
G=os.path.dirname(os.path.realpath(__file__))+'/greeter'
lock=open('/usr/share/cinnamon-screensaver/cinnamon-screensaver.css').read().replace('@theme_selected_bg_color','#dca27a')+open(G+'/lock.css').read()
for f in('gtk.css','gtk-dark.css'): open(f'{D}/gtk-3.0/{f}','a').write('\n'+lock)
shutil.copy(G+'/night-1.png',D+'/assets/lock.png')
for f in ('touch.svg','touch-dim.svg'): shutil.copy(G+'/'+f,D+'/assets/'+f)      # fingerprint symbol on the lock screen
shutil.copy(N+'/LICENSE',D+'/LICENSE')
open(D+'/index.theme','w').write('[Desktop Entry]\nType=X-GNOME-Metatheme\nName=Sarovar\nComment=Lotus lake: deep teal, copper and rose. App styles derived from Nordic (GPL-3.0)\nEncoding=UTF-8\n\n[X-GNOME-Metatheme]\nGtkTheme=Sarovar\nMetacityTheme=Sarovar\nIconTheme=Sarovar\nCursorTheme=Adwaita\nButtonLayout=menu:minimize,maximize,close\n')
# ---------- Cinnamon shell
src='/usr/share/cinnamon/theme'; c=D+'/cinnamon'; shutil.copytree(src,c)
for f in glob.glob(c+'/*.svg'): t=open(f).read(); open(f,'w').write(css(t))
t=css(open(c+'/cinnamon.css').read())
t+='''
/* ===== Sarovar ===== */
stage { font-family: "Inter"; color: #edf2f0; }
.panel-left { background-color: transparent; background-gradient-direction: horizontal; background-gradient-start: rgba(4,14,15,.72); background-gradient-end: rgba(6,19,20,.58); box-shadow: inset -1px 0 rgba(182,207,206,.14); font-weight: normal; color: #d7dfde; }
.panelLeft.vertical { padding-top: 10px; spacing: 2px; }
.panelRight.vertical { padding-bottom: 12px; spacing: 1px; }
.applet-box { border-radius: 12px; transition-duration: 120ms; }
.applet-box.vertical { padding: 6px 0; margin: 0 6px; }
.applet-box:hover { background-color: rgba(220,162,122,.16); }
.applet-box:checked { background-color: rgba(220,162,122,.24); }
.applet-label { font-family: "URW Gothic"; font-weight: normal; font-size: 13pt; color: #ffffff; text-align: center; }
.applet-separator.vertical { padding: 7px 16px; }
.applet-separator-line-vertical { background: rgba(182,207,206,.22); }
.system-status-icon { color: #d7dfde; }
.grouped-window-list-item-box { border-radius: 14px; }
.grouped-window-list-item-box.left { border-left-width: 0; margin: 1px 4px; padding: 5px 0; background-size: 5px 22px; }
.grouped-window-list-item-box:hover { background-color: rgba(237,242,240,.08); }
.grouped-window-list-item-box:active { border-color: transparent; background-color: transparent; background-image: url("dot.svg"); background-position: 47px 21px; }
.grouped-window-list-item-box:focus { border-color: transparent; background-color: rgba(220,162,122,.14); background-image: url("bar.svg"); background-position: 47px 13px; }
.grouped-window-list-item-demands-attention { background-color: rgba(242,174,181,.28); }
.grouped-window-list-badge, .grouped-window-list-notifications-badge { background-color: #dca27a; color: #1d120a; }
.menu, .popup-menu-content { border-radius: 14px; }
.menu { background-color: rgba(6,19,20,.97); border: 1px solid rgba(182,207,206,.16); box-shadow: 0 8px 28px rgba(0,0,0,.5); }
.popup-menu-item { border-radius: 9px; }
.popup-menu-item:active { background-color: rgba(220,162,122,.22); color: #ffffff; }
.notification, #notification { border-radius: 16px; background-color: rgba(6,19,20,.98); border: 1px solid rgba(220,162,122,.40); }
.dialog { border-radius: 18px; background-color: #071517; border: 1px solid rgba(182,207,206,.16); }
#Tooltip { border-radius: 9px; background-color: #0d1f22; border: 1px solid rgba(182,207,206,.16); padding: 6px 11px; }
.switcher-list { border-radius: 18px; background-color: rgba(6,19,20,.97); border: 1px solid rgba(182,207,206,.16); }
.grouped-window-list-thumbnail-menu { border-radius: 14px; border: 1px solid rgba(182,207,206,.16); background-color: rgba(6,19,20,.98); }
.media-keys-osd, .info-osd, .workspace-switch-osd { border-radius: 18px; background-color: rgba(6,19,20,.95); }
/* one frame per popup, lifted slightly off the bar */
.menu .popup-menu-content { background-color: transparent; border: 0; box-shadow: none; }
.menu.menu-left { margin: 0 0 10px 8px; }
.menu.sarovar-frost { border-radius: 18px; background-color: rgba(6,19,20,.60); border: 1px solid rgba(182,207,206,.18); }
.menu .slider, .popup-slider-menu-item .slider { -slider-active-background-color: #dca27a; -slider-background-color: rgba(182,207,206,.18); }
/* full-height lotus menu */
.menu.sarovar-menu { background-color: rgba(6,19,20,.5); margin: 0; border: 0; border-right: 1px solid rgba(182,207,206,.14); border-radius: 0; }
.sarovar-menu .popup-menu-content { background-color: transparent; border: 0; border-radius: 0; box-shadow: none; }
.calendar-today-day-label { font-family: "URW Gothic"; }
/* small text stays readable: at least 4.5 to 1 against the lake */
.popup-menu-item:insensitive, .calendar-other-month-day { color: #9cadac; }
#menu-search-entry StLabel.hint-text, #appmenu-search-entry StLabel.hint-text, .expo-workspaces-name-entry StLabel.hint-text, .prompt-dialog-password-entry StLabel.hint-text, .run-dialog-entry StLabel.hint-text { color: #9cadac; }
/* window switcher */
.sarovar-switcher { border-radius: 24px; padding: 20px 20px 12px; spacing: 10px; background-color: rgba(6,19,20,.56); border: 1px solid rgba(182,207,206,.20); }
.sarovar-switcher-row { spacing: 14px; padding: 7px 0; }
.sarovar-switcher-card { border-radius: 16px; padding: 11px; border: 1px solid transparent; background-color: rgba(4,14,15,.34); transition-duration: 110ms; }
.sarovar-switcher-card:selected { background-color: rgba(220,162,122,.24); border-color: rgba(229,180,143,.85); }
.sarovar-switcher-head { spacing: 9px; padding: 0 2px 9px; }
.sarovar-switcher-title { font-size: 10.5pt; color: #d7dfde; }
.sarovar-switcher-card:selected .sarovar-switcher-title { color: #ffffff; }
.sarovar-switcher-hint { font-size: 10pt; color: #b1c1c0; padding: 2px 0 4px; }
/* workspace overview: the lake stays in view */
.expo-background { background-color: rgba(4,11,12,.34); }
.expo-workspace-thumbnail-frame { border: 1px solid rgba(182,207,206,.30); }
.expo-workspace-thumbnail-frame#active { border: 2px solid #dca27a; }
.workspace-overview-background-shade { background-color: transparent; }
.workspace-thumbnails { spacing: 34px; }
.expo-workspaces-name-entry, .expo-workspaces-name-entry#selected { font-family: "URW Gothic"; font-size: 14pt; height: 1.5em; padding: 5px 20px; border-radius: 16px; border: 1px solid transparent; background-color: rgba(4,14,15,.42); color: #f0f5f2; }
.expo-workspaces-name-entry#selected { border-color: rgba(220,162,122,.65); background-color: rgba(220,162,122,.22); }
.expo-workspaces-name-entry:focus { border-color: #dca27a; }
.cinnamon-link { color: #dca27a; }
.cinnamon-link:hover { color: #f0c4a3; }
'''
open(c+'/cinnamon.css','w').write(t)
open(c+'/dot.svg','w').write('<svg xmlns="http://www.w3.org/2000/svg" width="5" height="22"><circle cx="2.5" cy="11" r="2.3" fill="#dca27a"/></svg>')
open(c+'/bar.svg','w').write('<svg xmlns="http://www.w3.org/2000/svg" width="5" height="22"><rect width="5" height="22" rx="2.5" fill="#dca27a"/></svg>')
Image.open(H+'/Pictures/wallpapers/sarovar.png').resize((320,200)).save(c+'/thumbnail.png')
# ---------- libadwaita apps
g=H+'/.config/gtk-4.0/gtk.css'
os.makedirs(os.path.dirname(g),exist_ok=True)
if not os.path.exists(g) or 'Sarovar' in open(g).read():
    k=dict(accent_color='#e5b48f',accent_bg_color='#b5714a',accent_fg_color='#ffffff',window_bg_color='#071517',window_fg_color='#edf2f0',view_bg_color='#051113',view_fg_color='#edf2f0',headerbar_bg_color='#0b1b1e',headerbar_fg_color='#edf2f0',headerbar_backdrop_color='#0a181a',sidebar_bg_color='#051113',sidebar_fg_color='#d3dcdb',sidebar_backdrop_color='#051113',secondary_sidebar_bg_color='#061315',card_bg_color='rgba(182,207,206,0.07)',card_fg_color='#edf2f0',popover_bg_color='#0b1b1e',popover_fg_color='#edf2f0',dialog_bg_color='#0b1b1e',dialog_fg_color='#edf2f0')
    open(g,'w').write('/* Sarovar */\n'+''.join(f'@define-color {a} {b};\n' for a,b in k.items())+':root {\n'+''.join(f'  --{a.replace("_","-")}: {b};\n' for a,b in k.items())+'}\n/* the calculator\'s history, or it turns grey */\n.history-view { background-color: @view_bg_color; }\n')
print('ok',os.path.getsize(D+'/gtk-3.0/gtk.css'),os.path.getsize(c+'/cinnamon.css'))
