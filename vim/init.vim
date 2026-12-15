if get(g:, 'nvimrc_loaded', 0) != 0
	finish
endif
let g:nvimrc_loaded = 1

let s:is_remote_ssh = (has('nvim-0.13') && v:startreason ==# 'remote-ssh') || $NVIM_APPNAME ==# 'nvim-remote'
let s:fallback_config_home = fnamemodify(resolve(expand('<sfile>:p')), ':h')
let s:config_home = ''

if !s:is_remote_ssh && exists('$_DOTFILES_PATH')
  let s:from_env = $_DOTFILES_PATH . '/vim'
  if filereadable(s:from_env . '/config.vim')
    let s:config_home = s:from_env
  endif
endif

if !s:is_remote_ssh && empty(s:config_home) && filereadable($HOME . '/.mydotfile')
  let s:from_mydotfile = trim(join(readfile($HOME . '/.mydotfile'), "\n")) . '/vim'
  if filereadable(s:from_mydotfile . '/config.vim')
    let s:config_home = s:from_mydotfile
  endif
endif

if empty(s:config_home)
  let s:config_home = s:fallback_config_home
endif

if s:is_remote_ssh
  for s:extra_bin in [expand('~/.local/share/mise/shims'), expand('~/.local/bin')]
    if isdirectory(s:extra_bin) && index(split($PATH, ':'), s:extra_bin) < 0
      let $PATH = s:extra_bin . ':' . $PATH
    endif
  endfor
endif

let g:config_home = s:config_home

let s:shared_nvim_data = empty($XDG_DATA_HOME) ? expand('~/.local/share/nvim') : ($XDG_DATA_HOME . '/nvim')
let g:plug_home = s:shared_nvim_data . '/lazy/bundle'

if index(split(&runtimepath, ','), g:config_home) < 0
  let &runtimepath = g:config_home . ',' . &runtimepath
endif

exec 'source ' . g:config_home . '/config.vim'

function SourceConfig(configName) abort
    let l:config_path = g:config_home . '/config/' . a:configName . '.vim'
    if filereadable(l:config_path)
      exec 'source ' . l:config_path
    endif
endfunction

function! HasInstall(plugName) abort
    let spec = get(get(g:, 'plugs', {}), a:plugName, {})
    if empty(spec)
      return 0
    endif
    " 判断插件是否已经安装在本地
    return isdirectory(g:plugs[a:plugName].dir)
endfunction

call SourceConfig('base')
exec 'luafile ' . g:config_home . '/config/base.lua'
call SourceConfig('plugin')
silent! packadd nvim.difftool
silent! packadd nvim.undotree

" https://github.com/neovide/neovide/discussions/1220
if exists('g:neovide')
  let g:neovide_input_use_logo=v:true
  " copy
  xnoremap <D-c> "+y

  " paste
  nnoremap <D-v> "+p
  inoremap <D-v> <Esc>"+pa
  cnoremap <D-v> <c-r>+
  tnoremap <D-v> <C-\><C-n>"+pi<right>

  " undo
  nnoremap <D-z> u
  inoremap <D-z> <Esc>ua

  " others
  if has('mac')
    nmap <silent> <D-C-f> :let g:neovide_fullscreen = get(g:, "neovide_fullscreen", 0) == 0 ? 1 : 0<cr>
  endif
endif

if g:as_ide && !get(g:, 'apple_terminal', 0)
  silent! colorscheme gruvbox-material
endif

let &packpath = &runtimepath

if filereadable($HOME . '/.nvimrc.local')
  exec 'source' $HOME . '/.nvimrc.local'
endif
