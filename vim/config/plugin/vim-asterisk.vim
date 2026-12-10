let g:asterisk#keeppos = 1

" Keep operator-pending mode unmapped so Neovim 0.13 multicursor `zq*`/`zq#`/`zqg*`/`zqg#` work natively.
nmap *  <Plug>(asterisk-z*)
nmap #  <Plug>(asterisk-z#)
nmap g* <Plug>(asterisk-gz*)
nmap g# <Plug>(asterisk-gz#)
xmap *  <Plug>(asterisk-z*)
xmap #  <Plug>(asterisk-z#)
xmap g* <Plug>(asterisk-gz*)
xmap g# <Plug>(asterisk-gz#)
