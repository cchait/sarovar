#! bash oh-my-bash.module
# Sarovar prompt: copper path, rose git branch, jade lotus-stem prompt.
_sv_c() { printf '\\[\\e[%sm\\]' "$1"; }
_sv_cop=$(_sv_c '1;38;2;226;170;130') _sv_rose=$(_sv_c '38;2;242;174;181') _sv_jade=$(_sv_c '1;38;2;143;211;182')
_sv_dim=$(_sv_c '38;2;110;150;141') _sv_err=$(_sv_c '1;38;2;240;122;138') _sv_off='\[\e[0m\]'
# PS0 runs just before each command; the arithmetic records the start time without printing
PS0='${_sv_blank:0:$((_sv_t0=EPOCHSECONDS,0))}'
_sv_blank=''

_sarovar_prompt() {
  local rc=${_sv_rc-$?} took='' git='' env='' host=''
  if [[ ${_sv_t0:-} ]]; then local s=$((EPOCHSECONDS-_sv_t0)); _sv_t0=''
    ((s>=3)) && { ((s>=60)) && took="$((s/60))m $((s%60))s" || took="${s}s"; }; fi
  _sv_branch='' _sv_marks='' _sv_ready=1
  local line dirty=0 ahead=0 behind=0
  while IFS= read -r line; do case $line in
    '# branch.head '*) _sv_branch=${line#\# branch.head };;
    '# branch.ab '*) line=${line#\# branch.ab +}; ahead=${line%% *}; behind=${line##*-};;
    [12u]' '*) dirty=1;;
  esac; done < <(GIT_OPTIONAL_LOCKS=0 timeout 0.4 git status --porcelain=v2 --branch --untracked-files=no 2>/dev/null)
  if [[ $_sv_branch ]]; then
    ((dirty)) && _sv_marks+=' ●'; ((ahead)) && _sv_marks+=" ↑$ahead"; ((behind)) && _sv_marks+=" ↓$behind"
    git="  ${_sv_dim}"$'\ue0a0'" ${_sv_rose}"'${_sv_branch}'"${_sv_cop}"'${_sv_marks}'
  fi
  _sv_venv=${VIRTUAL_ENV:+${VIRTUAL_ENV##*/}}; [[ $_sv_venv ]] && env="  ${_sv_dim}"'(${_sv_venv})'
  [[ ${SSH_CONNECTION:-} ]] && host="${_sv_rose}\u@\h  "
  local mark=$_sv_jade; ((rc)) && mark=$_sv_err
  PS1="\n${host}${_sv_cop}\w${git}${env}${took:+  ${_sv_dim}${took}}${_sv_off}\n${mark}❯${_sv_off} "
  PS2="${_sv_dim}·${_sv_off} "
}
if type _omb_util_add_prompt_command &>/dev/null && [[ ! ${SAROVAR_STANDALONE:-} ]]; then _omb_util_add_prompt_command _sarovar_prompt
else   # plain bash, or any other prompt framework: remember the exit code first, draw last
  _sarovar_save() { _sv_rc=$?; return $_sv_rc; }
  : "${PROMPT_DIRTRIM:=3}"
  [[ " ${PROMPT_COMMAND[*]} " == *" _sarovar_prompt "* ]] || PROMPT_COMMAND=(_sarovar_save "${PROMPT_COMMAND[@]}" _sarovar_prompt)
fi

_sv_ls='di=1;38;2;143;211;182:ln=38;2;242;174;181:ex=1;38;2;232;192;143'      # once, however many shells are opened inside each other
[[ ${LS_COLORS:-} == *"$_sv_ls"* ]] || export LS_COLORS="${LS_COLORS:-}:$_sv_ls"; unset _sv_ls

# The opening of a new terminal: the lotus lake, a greeting and a fortune. `fortune | cowsay` in ~/.bashrc draws this
# instead of the cow; once the terminal is ready, cowsay is the cow again.
_sv_dir=$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")
sarovar_greet() { python3 -I -S "$_sv_dir/greet.py" "$@"; }

# the greeting cow, dipped in the sunset: rose at the top, copper, then jade
cowsay() {
  if [[ -t 1 && ! ${_sv_ready:-} && $# -eq 0 && ! -t 0 && -r $_sv_dir/greet.py ]]; then sarovar_greet; return; fi
  if [[ ! -t 1 ]]; then command cowsay "$@"; return; fi
  command cowsay "$@" | awk '{l[NR]=$0} END{for(i=1;i<=NR;i++){t=NR>1?(i-1)/(NR-1):0; if(t<.5){u=t*2;r=242-16*u;g=174-4*u;b=181-51*u}else{u=(t-.5)*2;r=226-83*u;g=170+41*u;b=130+52*u} printf "\033[38;2;%d;%d;%dm%s\033[0m\n",r,g,b,l[i]}}'
}

# Used without a greeting of your own (the shared package): show the lake once, when a terminal opens.
if [[ ${SAROVAR_STANDALONE:-} && $- == *i* && -t 1 && ! ${_sv_ready:-} && -r $_sv_dir/greet.py ]] && ! grep -qsE '^[^#]*(cowsay|sarovar_greet)' ~/.bashrc; then
  { PATH=$PATH:/usr/games fortune -s 2>/dev/null || :; } | sarovar_greet
fi
