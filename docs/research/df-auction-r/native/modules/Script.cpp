/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80a6cf4
// Name: nsl::Script::Script
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Script.cpp:15
// Evidence: ev_2b8977f9b20bff01dd10712fd45d970e9f8c436780f57f185ca63e2850a01d39
/* DWARF original prototype: void Script(Script * this) */

void __thiscall nsl::Script::Script(Script *this)

{
  Token::Token(&this->tok);
                    /* try { // try from 080a6d15 to 080a6d19 has its CatchHandler @ 080a6d9a */
  TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&this->mLoadScriptLock);
                    /* try { // try from 080a6d25 to 080a6d29 has its CatchHandler @ 080a6d80 */
  std::
  vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  ::vector(&this->mParentNames);
                    /* try { // try from 080a6d35 to 080a6d39 has its CatchHandler @ 080a6d66 */
  std::
  vector<std::vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>,_std::allocator<std::vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>_>
  ::vector(&this->mChildNames);
                    /* try { // try from 080a6d45 to 080a6d49 has its CatchHandler @ 080a6d4c */
  std::
  vector<std::vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>,_std::allocator<std::vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>_>
  ::vector(&this->mChildValues);
  return;
}

// Address: 0x80a6dc0
// Name: nsl::Script::~Script
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Script.cpp:20
// Evidence: ev_f40f64f28758d14166c670198733b88d405656a4339b5998835f8d23bb4c3f98
/* DWARF original prototype: void ~Script(Script * this, int __in_chrg) */

void __thiscall nsl::Script::~Script(Script *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
                    /* try { // try from 080a6dd3 to 080a6dd7 has its CatchHandler @ 080a6dda */
  std::
  vector<std::vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>,_std::allocator<std::vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>_>
  ::~vector(&this->mChildValues,in_stack_ffffffe8);
                    /* try { // try from 080a6dff to 080a6e03 has its CatchHandler @ 080a6e06 */
  std::
  vector<std::vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>,_std::allocator<std::vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>_>
  ::~vector(&this->mChildNames,in_stack_ffffffe8);
                    /* try { // try from 080a6e2b to 080a6e2f has its CatchHandler @ 080a6e32 */
  std::
  vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  ::~vector(&this->mParentNames,in_stack_ffffffe8);
                    /* try { // try from 080a6e57 to 080a6e5b has its CatchHandler @ 080a6e5e */
  TThreadLock<nsl::ThreadLock_linux>::~TThreadLock(&this->mLoadScriptLock,in_stack_ffffffe8);
  Token::~Token(&this->tok,in_stack_ffffffe8);
  return;
}

// Address: 0x80a6e92
// Name: nsl::Script::load
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Script.cpp:25
// Evidence: ev_ce342a7fd6656bd8f6b651df2294f2aadcebb32d916ba2e641c9a3fc45fb1f95
/* DWARF original prototype: bool load(Script * this, char * filename) */

bool __thiscall nsl::Script::load(Script *this,char *filename)

{
  FILE *pFVar1;
  bool bVar2;
  char *line;
  char local_415 [1025];
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_> local_14;
  char local_d;
  
                    /* Unresolved local var: TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>
                       slock@[???]
                       Unresolved local var: bool ret@[???]
                       Unresolved local var: char[1025] buf@[???] */
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::TScopedLock
            (&local_14,&this->mLoadScriptLock);
  memset(local_415,0,0x401);
                    /* try { // try from 080a6ed8 to 080a6f61 has its CatchHandler @ 080a6f69 */
  Clear(this);
  this->depth = 0;
  line = "rb";
  pFVar1 = fopen(filename,"rb");
  this->fp = (FILE *)pFVar1;
  if (this->fp == (FILE *)0x0) {
    bVar2 = false;
  }
  else {
    do {
      local_d = fgetln(this,this->fp,local_415);
      line = local_415;
      parse(this,line);
    } while (local_d == '\x01');
    fclose((FILE *)this->fp);
    bVar2 = true;
  }
  TScopedLock<nsl::TThreadLock<nsl::ThreadLock_linux>_>::~TScopedLock(&local_14,(int)line);
  return bVar2;
}

// Address: 0x80a6f9c
// Name: nsl::Script::fgetln
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Script.cpp:53
// Evidence: ev_b1692b8b9551130c238be98861ba66445e14f93eefba11c81b026a8cf222d0ed
/* DWARF original prototype: bool fgetln(Script * this, FILE * fp, char * buf) */

bool __thiscall nsl::Script::fgetln(Script *this,FILE *fp,char *buf)

{
  int iVar1;
  int iVar2;
  int local_14;
  
                    /* Unresolved local var: int i@[???] */
  local_14 = 0;
  while( true ) {
    if (0x3ff < local_14) {
      return true;
    }
                    /* Unresolved local var: int code@[???] */
    iVar1 = fgetc((FILE *)fp);
    iVar2 = feof((FILE *)fp);
    if (iVar2 != 0) break;
    buf[local_14] = (char)iVar1;
    if (buf[local_14] == '\n') {
      buf[local_14] = '\0';
      if ((0 < local_14) && (buf[local_14 + -1] == '\r')) {
        buf[local_14 + -1] = '\0';
        return true;
      }
      return true;
    }
    local_14 = local_14 + 1;
  }
  buf[local_14] = '\0';
  return false;
}

// Address: 0x80a704e
// Name: nsl::Script::parse
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Script.cpp:78
// Evidence: ev_41c8174e406751cedaa6c4cf765a2e9caf478b30c40c3928972d0c893870f149
/* DWARF original prototype: bool parse(Script * this, char * line) */

bool __thiscall nsl::Script::parse(Script *this,char *line)

{
  bool bVar1;
  
  remove_comment(this,line);
  bVar1 = get_key_val(this,line);
  if (!bVar1) {
    puts(&DAT_0815fca8);
                    /* WARNING: Subroutine does not return */
    exit(1);
  }
  return true;
}

// Address: 0x80a709e
// Name: nsl::Script::remove_comment
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Script.cpp:91
// Evidence: ev_195ed1ba7245287af546002255b6f55c71e6e50b0667ce80f904d7b5c7a22bb8
/* DWARF original prototype: bool remove_comment(Script * this, char * line) */

bool __thiscall nsl::Script::remove_comment(Script *this,char *line)

{
  int local_18;
  int local_14;
  int local_10;
  
                    /* Unresolved local var: int i@[???] */
  local_18 = 0;
  while( true ) {
    if (0x3fd < local_18) {
      return false;
    }
                    /* Unresolved local var: int n@[???] */
    local_14 = 0;
                    /* Unresolved local var: int j@[???] */
    for (local_10 = 0; local_10 < 2; local_10 = local_10 + 1) {
      if (line[local_18 + local_10] == (&DAT_0815fcc7)[local_10]) {
        local_14 = local_14 + 1;
      }
    }
    if (local_14 == 2) break;
    local_18 = local_18 + 1;
  }
  memset(line + local_18,0,0x400 - local_18);
  return true;
}

// Address: 0x80a713c
// Name: nsl::Script::get_key_val
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Script.cpp:112
// Evidence: ev_bae6d90da097da3682d1981e1f55adbbc2d800e0b51d9cfcd51e009db4335d3b
/* DWARF original prototype: bool get_key_val(Script * this, char * line) */

bool __thiscall nsl::Script::get_key_val(Script *this,char *line)

{
  size_t size;
  char *pcVar1;
  size_t sVar2;
  vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  *pvVar3;
  basic_string<char,_std::char_traits<char>,_std::allocator<char>_> local_40;
  allocator<char> local_39;
  vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  local_38;
  vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  local_2c;
  basic_string<char,_std::char_traits<char>,_std::allocator<char>_> local_20;
  allocator<char> local_19;
  basic_string<char,_std::char_traits<char>,_std::allocator<char>_> local_18;
  allocator<char> local_11;
  int local_10;
  
                    /* Unresolved local var: int n_tok@[???] */
  size = strlen(line);
  Token::get_token(&this->tok,line,size);
  local_10 = Token::get_n_token(&this->tok);
  if (local_10 == 1) {
    std::allocator<char>::allocator();
                    /* try { // try from 080a71b3 to 080a71cd has its CatchHandler @ 080a720a */
    pcVar1 = Token::get_context(&this->tok,0);
    std::string::string(&local_40,pcVar1,(allocator *)&local_39);
                    /* try { // try from 080a71e1 to 080a71e5 has its CatchHandler @ 080a71e8 */
    std::
    vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
    ::push_back(&this->mParentNames,&local_40);
                    /* try { // try from 080a7203 to 080a7207 has its CatchHandler @ 080a720a */
    std::string::~string(&local_40);
    std::allocator<char>::~allocator(&local_39);
    std::
    vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
    ::vector(&local_38);
    pvVar3 = &local_38;
                    /* try { // try from 080a724e to 080a7252 has its CatchHandler @ 080a7255 */
    std::
    vector<std::vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>,_std::allocator<std::vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>_>
    ::push_back(&this->mChildNames,pvVar3);
    std::
    vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
    ::~vector(&local_38,(int)pvVar3);
    std::
    vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
    ::vector(&local_2c);
    pvVar3 = &local_2c;
                    /* try { // try from 080a7299 to 080a729d has its CatchHandler @ 080a72a0 */
    std::
    vector<std::vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>,_std::allocator<std::vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>_>
    ::push_back(&this->mChildValues,pvVar3);
    std::
    vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
    ::~vector(&local_2c,(int)pvVar3);
    Token::free_token(&this->tok,0);
  }
  else if (local_10 == 2) {
    std::allocator<char>::allocator();
                    /* try { // try from 080a72fd to 080a7317 has its CatchHandler @ 080a7372 */
    pcVar1 = Token::get_context(&this->tok,0);
    std::string::string(&local_20,pcVar1,(allocator *)&local_19);
    sVar2 = std::
            vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
            ::size(&this->mParentNames);
    pvVar3 = std::
             vector<std::vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>,_std::allocator<std::vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>_>
             ::operator[](&this->mChildNames,sVar2 - 1);
                    /* try { // try from 080a7349 to 080a734d has its CatchHandler @ 080a7350 */
    std::
    vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
    ::push_back(pvVar3,&local_20);
                    /* try { // try from 080a736b to 080a736f has its CatchHandler @ 080a7372 */
    std::string::~string(&local_20);
    std::allocator<char>::~allocator(&local_19);
    std::allocator<char>::allocator();
                    /* try { // try from 080a73b4 to 080a73ce has its CatchHandler @ 080a7429 */
    pcVar1 = Token::get_context(&this->tok,1);
    std::string::string(&local_18,pcVar1,(allocator *)&local_11);
    sVar2 = std::
            vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
            ::size(&this->mParentNames);
    pvVar3 = std::
             vector<std::vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>,_std::allocator<std::vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>_>
             ::operator[](&this->mChildValues,sVar2 - 1);
                    /* try { // try from 080a7400 to 080a7404 has its CatchHandler @ 080a7407 */
    std::
    vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
    ::push_back(pvVar3,&local_18);
                    /* try { // try from 080a7422 to 080a7426 has its CatchHandler @ 080a7429 */
    std::string::~string(&local_18);
    std::allocator<char>::~allocator(&local_11);
    Token::free_token(&this->tok,0);
    Token::free_token(&this->tok,1);
  }
  else if (local_10 != 0) {
    return false;
  }
  return true;
}

// Address: 0x80a7492
// Name: nsl::Script::get_sections
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Script.cpp:148
// Evidence: ev_a333aef5057774522ca05b6b96ab9f57f6134aae8feaf2a6a60e34108ef6179f
/* DWARF original prototype: bool get_sections(Script * this) */

bool __thiscall nsl::Script::get_sections(Script *this)

{
  int iVar1;
  vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  *pvVar2;
  size_t sVar3;
  uint local_14;
  uint local_10;
  
                    /* Unresolved local var: char * val@[???] */
                    /* Unresolved local var: size_t i@[???] */
  local_14 = 0;
  do {
    sVar3 = std::
            vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
            ::size(&this->mParentNames);
    if (sVar3 <= local_14) {
      return true;
    }
                    /* Unresolved local var: size_t j@[???] */
    local_10 = 0;
    while( true ) {
      pvVar2 = std::
               vector<std::vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>,_std::allocator<std::vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>_>
               ::operator[](&this->mChildNames,local_14);
      sVar3 = std::
              vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
              ::size(pvVar2);
      if (sVar3 <= local_10) break;
      pvVar2 = std::
               vector<std::vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>,_std::allocator<std::vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>_>
               ::operator[](&this->mChildValues,local_14);
      std::
      vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
      ::operator[](pvVar2,local_10);
      iVar1 = std::string::c_str();
      if (iVar1 == 0) {
        return false;
      }
      local_10 = local_10 + 1;
    }
    local_14 = local_14 + 1;
  } while( true );
}

// Address: 0x80a7548
// Name: nsl::Script::Clear
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Script.cpp:173
// Evidence: ev_4c4cfd3a644c929e0f9c5097b596a7a5c2f5ac0ba84b9446aebd8a6b569e7f89
/* DWARF original prototype: void Clear(Script * this) */

void __thiscall nsl::Script::Clear(Script *this)

{
  std::
  vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  ::clear(&this->mParentNames);
  std::
  vector<std::vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>,_std::allocator<std::vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>_>
  ::clear(&this->mChildNames);
  std::
  vector<std::vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>,_std::allocator<std::vector<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::allocator<std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>_>
  ::clear(&this->mChildValues);
  return;
}

// Address: 0x80a7580
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Script.cpp:179
// Evidence: ev_366c15cb75a1f9be9e89b95a3c90c729e9fd6b1c7ad3c91281016c251ecf0e1f
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
    if (nsl::GlobalInstance<nsl::Script>::sync == '\0') {
      nsl::GlobalInstance<nsl::Script>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&nsl::GlobalInstance<nsl::Script>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<nsl::Script>::sync,&__dso_handle);
    }
  }
  return;
}

// Address: 0x80a75fd
// Name: _GLOBAL__I__ZN3nsl6ScriptC2Ev
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Script.cpp:179
// Evidence: ev_ed3c530774dea963c4190933e5dbf0de7ac06769ae26f74a1ea050704e393e6b
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl6ScriptC2Ev(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

