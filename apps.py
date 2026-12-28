#!/usr/bin/python3
"""Sarovar colours for VS Code (its own colour setting). `apply` adds one block to settings.json; `remove` takes out only that block."""
import json, os, re, sys, shutil
H = os.path.expanduser('~'); KEY = 'workbench.colorCustomizations'; STATE = H + '/.local/share/sarovar-theme/vscode.json'
BG, SIDE, DEEP, BAR, LINE, TXT, DIM, COP = '#072120', '#061d1c', '#051918', '#0b2a29', '#a9dccf1f', '#dfeae4', '#8fb0a8', '#dca27a'
C = {'editor.background': BG, 'editor.foreground': TXT, 'editorGutter.background': BG, 'editorLineNumber.foreground': '#4b706a', 'editorLineNumber.activeForeground': COP, 'editorCursor.foreground': COP, 'editor.selectionBackground': '#b5714a66', 'editor.lineHighlightBackground': '#0e33314d', 'editor.lineHighlightBorder': '#00000000', 'editorWidget.background': BAR, 'editorWidget.border': LINE, 'editorSuggestWidget.selectedBackground': '#dca27a38', 'editorGroupHeader.tabsBackground': SIDE, 'editorGroup.border': LINE, 'breadcrumb.background': BG, 'breadcrumb.foreground': DIM, 'editorStickyScroll.background': BG, 'sideBySideEditor.horizontalBorder': LINE, 'minimap.background': BG, 'editorIndentGuide.background1': '#a9dccf17', 'editorIndentGuide.activeBackground1': '#dca27a66',
 'activityBar.background': DEEP, 'activityBar.foreground': COP, 'activityBar.inactiveForeground': '#7fa59b', 'activityBar.activeBorder': COP, 'activityBar.border': LINE, 'activityBarBadge.background': COP, 'activityBarBadge.foreground': '#1d120a',
 'sideBar.background': SIDE, 'sideBar.foreground': '#b9d0c8', 'sideBar.border': LINE, 'sideBarTitle.foreground': TXT, 'sideBarSectionHeader.background': SIDE, 'sideBarSectionHeader.border': LINE,
 'titleBar.activeBackground': BAR, 'titleBar.activeForeground': '#eef3ec', 'titleBar.inactiveBackground': '#0a2524', 'titleBar.inactiveForeground': DIM, 'titleBar.border': LINE, 'commandCenter.background': SIDE, 'commandCenter.border': LINE,
 'statusBar.background': DEEP, 'statusBar.foreground': '#a9c4bc', 'statusBar.border': LINE, 'statusBar.noFolderBackground': DEEP, 'statusBar.debuggingBackground': '#7a4a33', 'statusBarItem.remoteBackground': '#b5714a', 'statusBarItem.remoteForeground': '#ffffff',
 'tab.activeBackground': BG, 'tab.activeForeground': '#ffffff', 'tab.activeBorderTop': COP, 'tab.inactiveBackground': SIDE, 'tab.inactiveForeground': DIM, 'tab.border': '#00000000', 'tab.hoverBackground': BAR,
 'panel.background': SIDE, 'panel.border': LINE, 'panelTitle.activeBorder': COP, 'panelTitle.activeForeground': '#eef3ec', 'terminal.background': BG, 'terminal.foreground': '#eef3ec', 'terminalCursor.foreground': COP,
 'terminal.ansiBlack': '#123D3A', 'terminal.ansiRed': '#E07A86', 'terminal.ansiGreen': '#8FD3B6', 'terminal.ansiYellow': '#E8C08F', 'terminal.ansiBlue': '#7FB8C4', 'terminal.ansiMagenta': '#F2AEB5', 'terminal.ansiCyan': '#A6E3D2', 'terminal.ansiWhite': '#E4ECE7', 'terminal.ansiBrightBlack': '#5F857C', 'terminal.ansiBrightRed': '#F09AA4', 'terminal.ansiBrightGreen': '#A9E5CB', 'terminal.ansiBrightYellow': '#F3D2AA', 'terminal.ansiBrightBlue': '#9CCFDA', 'terminal.ansiBrightMagenta': '#F9C6C6', 'terminal.ansiBrightCyan': '#C2F0E3', 'terminal.ansiBrightWhite': '#FFFFFF',
 'list.activeSelectionBackground': '#dca27a38', 'list.activeSelectionForeground': '#ffffff', 'list.inactiveSelectionBackground': '#dca27a22', 'list.hoverBackground': '#eef3ec0f', 'list.focusOutline': '#dca27a80', 'list.highlightForeground': COP,
 'button.background': '#b5714a', 'button.foreground': '#ffffff', 'button.hoverBackground': '#c6825a', 'focusBorder': '#dca27a80', 'input.background': DEEP, 'input.foreground': TXT, 'input.border': LINE, 'dropdown.background': BAR, 'dropdown.border': LINE, 'menu.background': BAR, 'menu.foreground': TXT, 'menu.selectionBackground': '#dca27a38', 'quickInput.background': BAR, 'quickInputList.focusBackground': '#dca27a38', 'notifications.background': BAR, 'badge.background': COP, 'badge.foreground': '#1d120a', 'progressBar.background': COP, 'textLink.foreground': '#e5b48f', 'scrollbarSlider.background': '#a9dccf24', 'scrollbarSlider.hoverBackground': '#a9dccf40', 'chat.requestBackground': BAR, 'foreground': '#cfe0d9'}
def safely(path, text):
    """All of it or none of it; a link stays a link."""
    path = os.path.realpath(path)
    with open(path + '.sarovar-new', 'w', encoding='utf-8') as f: f.write(text); f.flush(); os.fsync(f.fileno())
    if os.path.exists(path): shutil.copymode(path, path + '.sarovar-new')
    os.replace(path + '.sarovar-new', path)
def files(): return [f for f in (H + f'/.config/{d}/User' for d in ('Code', 'VSCodium', 'Code - OSS')) if os.path.isdir(f)]
def apply():
    done = json.load(open(STATE)) if os.path.exists(STATE) else []
    for d in files():
        f = d + '/settings.json'; t = open(f).read() if os.path.exists(f) else ''
        if f in done:
            m = re.search(r'\s*// sarovar begin\n.*?// sarovar end\n?', t, re.S)
            if m: t = t[:m.start()] + t[m.end():]
            t = re.sub(r'^\{,', '{', t)
        if KEY in t: print('VS Code: you already have colour changes of your own, left alone'); continue
        i = t.find('{')
        if t.strip() and i < 0: continue
        rest = t[i+1:] if t.strip() else '\n}\n'
        empty = not re.sub(r'//.*|/\*.*?\*/', '', rest, flags=re.S if '/*' in rest else 0).strip(' \n\t}')
        block = '\n    // sarovar begin\n    ' + json.dumps(KEY) + ': ' + json.dumps(C, indent=8).replace('\n}', '\n    }') + ('' if empty else ',') + '\n    // sarovar end\n'
        if f not in done:
            os.makedirs(os.path.dirname(STATE), exist_ok=True)
            if t: shutil.copy(f, os.path.dirname(STATE) + '/vscode-settings-before.json')
            done.append(f)
        safely(f, (t[:i+1] if t.strip() else '{') + block + rest.lstrip('\n')); print('VS Code coloured:', f)
    if done: json.dump(done, open(STATE, 'w'))
def remove():
    if not os.path.exists(STATE): return
    for f in json.load(open(STATE)):
        if not os.path.exists(f): continue
        t = open(f).read(); n = re.sub(r'\n?[ \t]*// sarovar begin\n.*?// sarovar end\n?', '\n', t, count=1, flags=re.S)
        b = os.path.dirname(STATE) + '/vscode-settings-before.json'; same = lambda x: ''.join(x.split())
        if os.path.exists(b) and same(open(b).read()) == same(n): n = open(b).read()     # nothing else changed: exact original
        if n.strip() == '{\n}' or n.strip() == '{}': os.remove(f)
        else: safely(f, n)
    os.remove(STATE)
{'apply': apply, 'remove': remove}[sys.argv[1]]()
