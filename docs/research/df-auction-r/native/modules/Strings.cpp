/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x8097858
// Name: StringData::incRef
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:29
// Evidence: ev_f83452a01153f2e1935f9b772e792a00206210b9108abbeb631d7651f77d5fd4
/* DWARF original prototype: void incRef(StringData * this) */

void __thiscall StringData::incRef(StringData *this)

{
  LOCK();
  this->refCount_ = this->refCount_ + 1;
  UNLOCK();
  return;
}

// Address: 0x8097864
// Name: StringData::decRef
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:34
// Evidence: ev_f433003475090ddcb6bfe2a74fffd75ff3f798d588d5f7068ff7bb1b4534933f
/* DWARF original prototype: void decRef(StringData * this) */

void __thiscall StringData::decRef(StringData *this)

{
  int iVar1;
  byte *pbVar2;
  
  if (this->refCount_ < 1) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("refCount_ > 0","../../Include/Core/Strings.cpp",0x23,"void StringData::decRef()")
    ;
  }
  LOCK();
  iVar1 = this->refCount_;
  this->refCount_ = this->refCount_ + -1;
  UNLOCK();
  if (iVar1 == 1 || iVar1 + -1 < 0) {
    if (this->size_ < 1) {
                    /* WARNING: Subroutine does not return */
      __assert_fail("size_ > 0","../../Include/Core/Strings.cpp",0x27,"void StringData::decRef()");
    }
    pbVar2 = getBuffer(this);
    if (pbVar2[this->size_ + -1] != '\0') {
                    /* WARNING: Subroutine does not return */
      __assert_fail("getBuffer()[size_-1] == 0","../../Include/Core/Strings.cpp",0x28,
                    "void StringData::decRef()");
    }
    ::free(this);
  }
  return;
}

// Address: 0x8097930
// Name: StringData::isUnique
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:47
// Evidence: ev_f4ac372da9e1f04b756fe734a76c376cd7632e30fcf3e82adfe6a34a864581e9
/* DWARF original prototype: bool isUnique(StringData * this) */

bool __thiscall StringData::isUnique(StringData *this)

{
  return this->refCount_ == 1;
}

// Address: 0x8097940
// Name: StringData::isShared
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:52
// Evidence: ev_5cefa7e251e174e1cad00f1f592ab675a08ae3aedbdfa0c967aa3609784fd7c2
/* DWARF original prototype: bool isShared(StringData * this) */

bool __thiscall StringData::isShared(StringData *this)

{
  return 1 < this->refCount_;
}

// Address: 0x8097950
// Name: StringData::getSize
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:57
// Evidence: ev_88be341fcb5fed6a9e5e151a27f839f9caee7314a72aaabb4eb463126332c562
/* DWARF original prototype: int32 getSize(StringData * this) */

int32 __thiscall StringData::getSize(StringData *this)

{
  return this->size_;
}

// Address: 0x809795c
// Name: StringData::getBuffer
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:62
// Evidence: ev_95343e9ede8ccf3aa03cb85c6189c979424f46382de13bad49e7ef35efd60d8a
/* DWARF original prototype: byte * getBuffer(StringData * this) */

byte * __thiscall StringData::getBuffer(StringData *this)

{
  return (byte *)(this + 1);
}

// Address: 0x8097968
// Name: StringData::create
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:67
// Evidence: ev_e37a8c02b17fbf736b8667f7228ad958fd7f61e9c51b2f65b67cc05116f58588
StringData * StringData::create(int32 size)

{
  StringData *pSVar1;
  
                    /* Unresolved local var: StringData * data@[???] */
  if (size < 1) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("size > 0","../../Include/Core/Strings.cpp",0x44,
                  "static StringData* StringData::create(int32)");
  }
  pSVar1 = malloc(size + 8);
  if (pSVar1 == (StringData *)0x0) {
    pSVar1 = (StringData *)0x0;
  }
  else {
    pSVar1->refCount_ = 0;
    pSVar1->size_ = size;
  }
  return pSVar1;
}

// Address: 0x80979ce
// Name: CharStringData::getLength
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:83
// Evidence: ev_dde957aa3f0872cd3e8a6c466e5ec0fe4f42bea7bc03744f880dc08a3f38698e
/* DWARF original prototype: int32 getLength(CharStringData * this) */

int32 __thiscall CharStringData::getLength(CharStringData *this)

{
  return (this->super_StringData).size_ + -1;
}

// Address: 0x80979dc
// Name: CharStringData::getBuffer
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:88
// Evidence: ev_599d7639bbc0895e04b5db1f082304300911f5c2b85dda57a72f7c81a5a56c9b
/* DWARF original prototype: char * getBuffer(CharStringData * this) */

char * __thiscall CharStringData::getBuffer(CharStringData *this)

{
  return (char *)(this + 1);
}

// Address: 0x80979e8
// Name: CharStringData::create
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:93
// Evidence: ev_89458fbe5bcb91461505bf901093b79cfe5a438d42faec64a9eb06e43c0d7611
CharStringData * CharStringData::create(int32 length)

{
  StringData *pSVar1;
  
                    /* Unresolved local var: int32 size@[???]
                       Unresolved local var: CharStringData * data@[???] */
  if (0 < length) {
    pSVar1 = StringData::create(length + 1);
    if (pSVar1 == (StringData *)0x0) {
      pSVar1 = (StringData *)0x0;
    }
    return (CharStringData *)pSVar1;
  }
                    /* WARNING: Subroutine does not return */
  __assert_fail("length > 0","../../Include/Core/Strings.cpp",0x5e,
                "static CharStringData* CharStringData::create(int32)");
}

// Address: 0x8097a42
// Name: CharStringData::createTerminated
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:106
// Evidence: ev_675c2446534983d2fdf499ef22eddb400e523e919691eca64a7f7dd263fc4996
CharStringData * CharStringData::createTerminated(int32 length)

{
  CharStringData *this;
  char *pcVar1;
  
                    /* Unresolved local var: CharStringData * data@[???] */
  this = create(length);
  pcVar1 = getBuffer(this);
  pcVar1[length] = '\0';
  return this;
}

// Address: 0x8097a6e
// Name: CharString::CharString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:117
// Evidence: ev_3c0306f3dcf0d495ce8fcf5da8827e95cb49379e98f1d27f7fcd53818670b1ba
/* DWARF original prototype: void CharString(CharString * this) */

void __thiscall CharString::CharString(CharString *this)

{
  attachData(this,s_emptyCharStringData);
  return;
}

// Address: 0x8097a8a
// Name: CharString::CharString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:122
// Evidence: ev_ce6aedcc449ce3d862c713e480ad3fa1638b17052d920cfe166966b604432425
/* DWARF original prototype: void CharString(CharString * this, CharString * src) */

void __thiscall CharString::CharString(CharString *this,CharString *src)

{
  CharStringData *newData;
  
                    /* Unresolved local var: CharStringData * srcData@[???] */
  newData = getData(src);
  attachData(this,newData);
  return;
}

// Address: 0x8097ab2
// Name: CharString::CharString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:128
// Evidence: ev_57defb9227ca2d587871503a46ea6f5031d43a3cf6948bb3bde55653cf76875f
/* DWARF original prototype: void CharString(CharString * this, char * src) */

void __thiscall CharString::CharString(CharString *this,char *src)

{
  size_t length;
  CharStringData *this_00;
  char *__dest;
  
                    /* Unresolved local var: int32 length@[???]
                       Unresolved local var: CharStringData * data@[???] */
  length = strlen(src);
  if (length == 0) {
    attachData(this,s_emptyCharStringData);
  }
  else {
    this_00 = CharStringData::create(length);
    __dest = CharStringData::getBuffer(this_00);
    memcpy(__dest,src,length + 1);
    attachData(this,this_00);
  }
  return;
}

// Address: 0x8097b30
// Name: CharString::CharString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:144
// Evidence: ev_532c68daa7464d4e37279cffb74a4f400a429b6d293a035c3200db8d9cd9784d
/* DWARF original prototype: void CharString(CharString * this, char * src, int32 length) */

void __thiscall CharString::CharString(CharString *this,char *src,int32 length)

{
  CharStringData *this_00;
  char *__dest;
  
                    /* Unresolved local var: CharStringData * data@[???] */
  if (length == 0) {
    attachData(this,s_emptyCharStringData);
  }
  else {
    this_00 = CharStringData::createTerminated(length);
    __dest = CharStringData::getBuffer(this_00);
    memcpy(__dest,src,length);
    attachData(this,this_00);
  }
  return;
}

// Address: 0x8097b9a
// Name: CharString::CharString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:159
// Evidence: ev_ea7aa93c4438563a6555b75702598348bbffb076967988d022e9e98c7730c72f
/* DWARF original prototype: void CharString(CharString * this, string * src) */

void __thiscall CharString::CharString(CharString *this,string *src)

{
  int length;
  CharStringData *this_00;
  void *__src;
  char *__dest;
  
                    /* Unresolved local var: int32 length@[???]
                       Unresolved local var: CharStringData * data@[???] */
  length = std::string::size();
  if (length == 0) {
    attachData(this,s_emptyCharStringData);
  }
  else {
    this_00 = CharStringData::create(length);
    __src = (void *)std::string::c_str();
    __dest = CharStringData::getBuffer(this_00);
    memcpy(__dest,__src,length + 1);
    attachData(this,this_00);
  }
  return;
}

// Address: 0x8097c24
// Name: CharString::CharString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:175
// Evidence: ev_eae91a2515d833cddf00e00a2c485d4685613b7679dd956d53611d5220346c3e
/* DWARF original prototype: void CharString(CharString * this, char src) */

void __thiscall CharString::CharString(CharString *this,char src)

{
  CharStringData *this_00;
  char *pcVar1;
  
                    /* Unresolved local var: CharStringData * data@[???] */
  this_00 = CharStringData::createTerminated(1);
  pcVar1 = CharStringData::getBuffer(this_00);
  *pcVar1 = src;
  attachData(this,this_00);
  return;
}

// Address: 0x8097c64
// Name: CharString::CharString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:184
// Evidence: ev_24de0bbf7102bb10e44a490c9c492e482929f2043dd82cb755bfc02c64a12ac4
/* DWARF original prototype: void CharString(CharString * this, CharStringData * newData) */

void __thiscall CharString::CharString(CharString *this,CharStringData *newData)

{
  attachData(this,newData);
  return;
}

// Address: 0x8097c7e
// Name: CharString::~CharString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:189
// Evidence: ev_049b97bac2118353457f7d03b190c20d73349b157f0737356b005be8f7315c70
/* DWARF original prototype: void ~CharString(CharString * this, int __in_chrg) */

void __thiscall CharString::~CharString(CharString *this,int __in_chrg)

{
  StringData *this_00;
  
  this_00 = &getData(this)->super_StringData;
  StringData::decRef(this_00);
  return;
}

// Address: 0x8097c9a
// Name: CharString::isWhiteSpace
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:195
// Evidence: ev_528f40c43a929adf8c4a1a57bc3bedcfcaa94f1f6e896b78c6c76808339304f2
/* DWARF original prototype: bool isWhiteSpace(CharString * this) */

bool __thiscall CharString::isWhiteSpace(CharString *this)

{
  int iVar1;
  char *local_10;
  
                    /* Unresolved local var: char * buf@[???] */
  local_10 = this->buffer_;
  while( true ) {
    if (*local_10 == '\0') {
      return true;
    }
    iVar1 = isspace((int)*local_10);
    if (iVar1 == 0) break;
    local_10 = local_10 + 1;
  }
  return false;
}

// Address: 0x8097ce0
// Name: CharString::getHash
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:205
// Evidence: ev_5518238b7892f655d445a1e1d55bcea539ebe81a33e8ad433ba57e35137052f4
/* DWARF original prototype: uint32 getHash(CharString * this) */

uint32 __thiscall CharString::getHash(CharString *this)

{
  char cVar1;
  bool bVar2;
  uint32 local_18;
  char *local_14;
  
                    /* Unresolved local var: uint32 value@[???]
                       Unresolved local var: char * str@[???] */
  bVar2 = isEmpty(this);
  if (bVar2) {
    local_18 = 0;
  }
  else {
    local_18 = 0;
    local_14 = this->buffer_;
    while( true ) {
                    /* Unresolved local var: char c@[???] */
      cVar1 = *local_14;
      local_14 = local_14 + 1;
      if (cVar1 == '\0') break;
      local_18 = local_18 * 0x1003f + (int)cVar1;
    }
    if (local_18 == 0) {
      local_18 = 1;
    }
  }
  return local_18;
}

// Address: 0x8097d52
// Name: CharString::getAt
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:225
// Evidence: ev_5f66314aee469db9b522952498b1b5ff30f5e8855a58446e4bdd4d4ca1759da8
/* DWARF original prototype: char getAt(CharString * this, int32 idx) */

char __thiscall CharString::getAt(CharString *this,int32 idx)

{
  int32 iVar1;
  
  if (-1 < idx) {
    iVar1 = length(this);
    if (idx <= iVar1) {
      return this->buffer_[idx];
    }
  }
                    /* WARNING: Subroutine does not return */
  __assert_fail("(idx >= 0) && (idx <= length())","../../Include/Core/Strings.cpp",0xe2,
                "char CharString::getAt(int32) const");
}

// Address: 0x8097da2
// Name: CharString::setAt
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:231
// Evidence: ev_590d3b170f52b58deb0c364b1b0747067549d6a0557e28599adb5ae9bfb011f1
/* DWARF original prototype: CharString setAt(CharString * this, int32 idx, char ch) */

CharString __thiscall CharString::setAt(CharString *this,int32 idx,char ch)

{
  int32 iVar1;
  CharStringData *this_00;
  CharStringData *this_01;
  char *pcVar2;
  char *__dest;
  int3 in_stack_0000000d;
  char in_stack_00000010;
  
                    /* Unresolved local var: CharStringData * thisData@[???]
                       Unresolved local var: CharStringData * newData@[???] */
  if (-1 < in_stack_0000000d) {
    iVar1 = length((CharString *)idx);
    if (_ch < iVar1) {
      if (in_stack_00000010 == '\0') {
                    /* WARNING: Subroutine does not return */
        __assert_fail("ch != 0","../../Include/Core/Strings.cpp",0xe9,
                      "CharString CharString::setAt(int32, char)");
      }
      if (*(char *)(*(int *)idx + _ch) == in_stack_00000010) {
        CharString(this,(CharString *)idx);
      }
      else {
        this_00 = getData((CharString *)idx);
        iVar1 = CharStringData::getLength(this_00);
        this_01 = CharStringData::create(iVar1);
        iVar1 = CharStringData::getLength(this_00);
        pcVar2 = CharStringData::getBuffer(this_00);
        __dest = CharStringData::getBuffer(this_01);
        memcpy(__dest,pcVar2,iVar1 + 1);
        pcVar2 = CharStringData::getBuffer(this_01);
        pcVar2[_ch] = in_stack_00000010;
        CharString(this,this_01);
      }
      return (CharString)(char *)this;
    }
  }
                    /* WARNING: Subroutine does not return */
  __assert_fail("(idx >= 0) && (idx < length())","../../Include/Core/Strings.cpp",0xe8,
                "CharString CharString::setAt(int32, char)");
}

// Address: 0x8097ed4
// Name: CharString::startsWith
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:248
// Evidence: ev_6ec72a82ca5d067322ea4f21e30ab39389c793b5bb65e71d631a06da5aa29123
/* DWARF original prototype: bool startsWith(CharString * this, char * pat, bool isIgnoreCase) */

bool __thiscall CharString::startsWith(CharString *this,char *pat,bool isIgnoreCase)

{
  size_t __n;
  int32 iVar1;
  char *pcVar2;
  int iVar3;
  bool bVar4;
  
                    /* Unresolved local var: int32 patLength@[???] */
  __n = strlen(pat);
  iVar1 = length(this);
  if (iVar1 < (int)__n) {
    bVar4 = false;
  }
  else if (isIgnoreCase) {
    pcVar2 = c_str(this);
    iVar3 = strncasecmp(pcVar2,pat,__n);
    bVar4 = iVar3 == 0;
  }
  else {
    pcVar2 = c_str(this);
    iVar3 = strncmp(pcVar2,pat,__n);
    bVar4 = iVar3 == 0;
  }
  return bVar4;
}

// Address: 0x8097f66
// Name: CharString::endsWith
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:260
// Evidence: ev_06933b82ba5c440d687b467158ab380db9417139d46c06b1588d97ba9d097788
/* DWARF original prototype: bool endsWith(CharString * this, char * pat, bool isIgnoreCase) */

bool __thiscall CharString::endsWith(CharString *this,char *pat,bool isIgnoreCase)

{
  size_t __n;
  int32 iVar1;
  char *pcVar2;
  int iVar3;
  bool bVar4;
  
                    /* Unresolved local var: int32 patLength@[???] */
  __n = strlen(pat);
  iVar1 = length(this);
  if (iVar1 < (int)__n) {
    bVar4 = false;
  }
  else if (isIgnoreCase) {
    pcVar2 = c_str(this);
    iVar1 = length(this);
    iVar3 = strncasecmp(pcVar2 + (iVar1 - __n),pat,__n);
    bVar4 = iVar3 == 0;
  }
  else {
    pcVar2 = c_str(this);
    iVar1 = length(this);
    iVar3 = strncmp(pcVar2 + (iVar1 - __n),pat,__n);
    bVar4 = iVar3 == 0;
  }
  return bVar4;
}

// Address: 0x8098032
// Name: CharString::front
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:272
// Evidence: ev_ef6dea0920996b840beed6202bf835572929065018cb36e677f20862c55d1569
/* DWARF original prototype: char front(CharString * this) */

char __thiscall CharString::front(CharString *this)

{
  return *this->buffer_;
}

// Address: 0x8098040
// Name: CharString::back
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:277
// Evidence: ev_f887dfdfa46ac757a88e718a24fa0bb0529eff24688cba7ac602095aa20fdeda
/* DWARF original prototype: char back(CharString * this) */

char __thiscall CharString::back(CharString *this)

{
  char *pcVar1;
  char cVar2;
  int32 iVar3;
  
  iVar3 = length(this);
  if (iVar3 == 0) {
    cVar2 = '\0';
  }
  else {
    pcVar1 = this->buffer_;
    iVar3 = length(this);
    cVar2 = pcVar1[iVar3 + -1];
  }
  return cVar2;
}

// Address: 0x809807c
// Name: CharString::begin
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:282
// Evidence: ev_11ddd17054e3d98c03da9c76fdc3cd28766b9a178d0c14b1cbc2fbcc316a0618
/* DWARF original prototype: const_iterator begin(CharString * this) */

const_iterator __thiscall CharString::begin(CharString *this)

{
  return this->buffer_;
}

// Address: 0x8098086
// Name: CharString::end
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:287
// Evidence: ev_fdc7f6ab551b55e959455ce7c02dbdd385f0c517a3b0f975ecf8362db14c269a
/* DWARF original prototype: const_iterator end(CharString * this) */

const_iterator __thiscall CharString::end(CharString *this)

{
  char *pcVar1;
  int32 iVar2;
  
  pcVar1 = this->buffer_;
  iVar2 = length(this);
  return pcVar1 + iVar2;
}

// Address: 0x80980a6
// Name: CharString::assign
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:292
// Evidence: ev_1fc7e494fcf8f21a520eee1a2ed48ac27b89879ebca37b3525267a6126cbde66
/* DWARF original prototype: void assign(CharString * this, char * src) */

void __thiscall CharString::assign(CharString *this,char *src)

{
  size_t srcLength;
  
  srcLength = strlen(src);
  assign(this,src,srcLength);
  return;
}

// Address: 0x80980d0
// Name: CharString::assign
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:297
// Evidence: ev_18e0c8311f605cd32170106fad7182143997b73b88dd1a26f2ea98126cb202e3
/* DWARF original prototype: void assign(CharString * this, char * src, int32 srcLength) */

void __thiscall CharString::assign(CharString *this,char *src,int32 srcLength)

{
  CharStringData *this_00;
  char *__dest;
  
                    /* Unresolved local var: CharStringData * newData@[???] */
  if (srcLength == 0) {
    clear(this);
  }
  else {
    this_00 = CharStringData::createTerminated(srcLength);
    __dest = CharStringData::getBuffer(this_00);
    memcpy(__dest,src,srcLength);
    replaceData(this,this_00);
  }
  return;
}

// Address: 0x8098132
// Name: CharString::assign
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:314
// Evidence: ev_0c5a61d2ccd2b655cbf061cf98956789083c2628751fd8c14c5da0be1acf3222
/* DWARF original prototype: void assign(CharString * this, CharString * src) */

void __thiscall CharString::assign(CharString *this,CharString *src)

{
  CharStringData *pCVar1;
  CharStringData *pCVar2;
  
  pCVar1 = getData(this);
  pCVar2 = getData(src);
  if (pCVar1 != pCVar2) {
    pCVar1 = getData(src);
    replaceData(this,pCVar1);
  }
  return;
}

// Address: 0x809817e
// Name: CharString::assign
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:321
// Evidence: ev_19969cda77b707103094ef79d6d97da9b3f4b03b5e41a1c9b1120db8445306ac
/* DWARF original prototype: void assign(CharString * this, char src) */

void __thiscall CharString::assign(CharString *this,char src)

{
  CharStringData *this_00;
  char *pcVar1;
  
                    /* Unresolved local var: CharStringData * newData@[???] */
  if (src == '\0') {
    clear(this);
  }
  else {
    this_00 = CharStringData::createTerminated(1);
    pcVar1 = CharStringData::getBuffer(this_00);
    *pcVar1 = src;
    replaceData(this,this_00);
  }
  return;
}

// Address: 0x80981d2
// Name: CharString::clear
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:338
// Evidence: ev_780779e777ed842de8ec2692c12eb2f94c4ec9ed3b2747962729232d1545417f
/* DWARF original prototype: void clear(CharString * this) */

void __thiscall CharString::clear(CharString *this)

{
  bool bVar1;
  
  bVar1 = isEmpty(this);
  if (!bVar1) {
    replaceData(this,s_emptyCharStringData);
  }
  return;
}

// Address: 0x8098200
// Name: CharString::operator[]
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:346
// Evidence: ev_df006902ef7ad3673a48e24d5f1e5518c770861c7216e06bf0de66e7288313cc
/* DWARF original prototype: char operator[](CharString * this, int idx) */

char __thiscall CharString::operator[](CharString *this,int idx)

{
  char cVar1;
  
  cVar1 = getAt(this,idx);
  return cVar1;
}

// Address: 0x809821a
// Name: CharString::operator_const_char*
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:351
// Evidence: ev_6e1e4a264c9c1c225da16b64773f9bf08149f378dec3a83370120f954f1a9928
/* DWARF original name: operator const char*
   DWARF original prototype: char * operator_const_char*(CharString * this) */

char * __thiscall CharString::operator_const_char_(CharString *this)

{
  return this->buffer_;
}

// Address: 0x8098224
// Name: CharString::operator=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:356
// Evidence: ev_2a2a311c2ce98aa6a98209584703868283a7abfdf75f749006935d6e06dfb234
/* DWARF original prototype: CharString * operator=(CharString * this, char * src) */

CharString * __thiscall CharString::operator=(CharString *this,char *src)

{
  assign(this,src);
  return this;
}

// Address: 0x8098242
// Name: CharString::operator=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:362
// Evidence: ev_f8e593445c9e15a645646827a17972c870483a77c76ab7b816493bf9f3fe8f34
/* DWARF original prototype: CharString * operator=(CharString * this, CharString * src) */

CharString * __thiscall CharString::operator=(CharString *this,CharString *src)

{
  assign(this,src);
  return this;
}

// Address: 0x8098260
// Name: CharString::operator=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:368
// Evidence: ev_3b65d457b8394c67fee0d20b014fb2c1eea5e9529fb3f90f3e43a60dd0d5175d
/* DWARF original prototype: CharString * operator=(CharString * this, string * src) */

CharString * __thiscall CharString::operator=(CharString *this,string *src)

{
  int32 srcLength;
  char *src_00;
  
  srcLength = std::string::size();
  src_00 = (char *)std::string::c_str();
  assign(this,src_00,srcLength);
  return this;
}

// Address: 0x809829c
// Name: CharString::operator=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:374
// Evidence: ev_2ac6d442bd7cbb44a73e96de729812eff6194d22ef03439d237274e83b9cedf1
/* DWARF original prototype: CharString * operator=(CharString * this, char src) */

CharString * __thiscall CharString::operator=(CharString *this,char src)

{
  assign(this,src);
  return this;
}

// Address: 0x80982c0
// Name: CharString::attachData
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:380
// Evidence: ev_a3c7408d4337f086e5e83c9367412436383cf46e4f39f59293923a06c89a38b4
/* DWARF original prototype: void attachData(CharString * this, CharStringData * newData) */

void __thiscall CharString::attachData(CharString *this,CharStringData *newData)

{
  char *pcVar1;
  
  StringData::incRef(&newData->super_StringData);
  pcVar1 = CharStringData::getBuffer(newData);
  this->buffer_ = pcVar1;
  return;
}

// Address: 0x80982e4
// Name: CharString::replaceData
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:386
// Evidence: ev_f45271d3245a747886104cd40ff8005855970f137e35d4b93ed642093caba20a
/* DWARF original prototype: void replaceData(CharString * this, CharStringData * newData) */

void __thiscall CharString::replaceData(CharString *this,CharStringData *newData)

{
  StringData *this_00;
  char *pcVar1;
  
                    /* Unresolved local var: CharStringData * oldData@[???] */
  this_00 = &getData(this)->super_StringData;
  StringData::incRef(&newData->super_StringData);
  pcVar1 = CharStringData::getBuffer(newData);
  this->buffer_ = pcVar1;
  StringData::decRef(this_00);
  return;
}

// Address: 0x8098320
// Name: CharString::getData
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:394
// Evidence: ev_30ff143530934919783fd7e3271b919873c8b6e52b648e05aa093743e0aa16e1
/* DWARF original prototype: CharStringData * getData(CharString * this) */

CharStringData * __thiscall CharString::getData(CharString *this)

{
  return (CharStringData *)(this->buffer_ + -8);
}

// Address: 0x809832e
// Name: CharString::find
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:399
// Evidence: ev_2f01feddac0ea2214a9c2149e18e427f3ca3cf559ada59bd3835c5ff312ecb46
/* DWARF original prototype: int32 find(CharString * this, char * pat) */

int32 __thiscall CharString::find(CharString *this,char *pat)

{
  size_t patLength;
  int32 iVar1;
  
  patLength = strlen(pat);
  iVar1 = find(this,0,pat,patLength);
  return iVar1;
}

// Address: 0x8098360
// Name: CharString::find
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:404
// Evidence: ev_dc84fb4589f9433aceef18adca9f01f46867604f167b03dd74981c62a3ea390f
/* DWARF original prototype: int32 find(CharString * this, int32 pos, char * pat) */

int32 __thiscall CharString::find(CharString *this,int32 pos,char *pat)

{
  size_t patLength;
  int32 iVar1;
  
  patLength = strlen(pat);
  iVar1 = find(this,pos,pat,patLength);
  return iVar1;
}

// Address: 0x8098390
// Name: CharString::find
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:409
// Evidence: ev_f9461ca1a584c17d4b2b171d5082c6f925598985fe931522ad6b3ba51e3e7711
/* DWARF original prototype: int32 find(CharString * this, char * pat, int32 patLength) */

int32 __thiscall CharString::find(CharString *this,char *pat,int32 patLength)

{
  int32 iVar1;
  
  iVar1 = find(this,0,pat,patLength);
  return iVar1;
}

// Address: 0x80983ba
// Name: CharString::find
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:414
// Evidence: ev_d2eed3814da3ffb33e4db7ee421da497b2885095933e6a7e4d240934e94508aa
/* DWARF original prototype: int32 find(CharString * this, int32 pos, char * pat, int32 patLength)
    */

int32 __thiscall CharString::find(CharString *this,int32 pos,char *pat,int32 patLength)

{
  bool bVar1;
  int32 iVar2;
  char *pcVar3;
  int iVar4;
  int32 local_10;
  
                    /* Unresolved local var: char * strBuf@[???]
                       Unresolved local var: int32 endPos@[???] */
  if (patLength != 0) {
    if ((pos < 0) || (iVar2 = length(this), iVar2 - pos < patLength)) {
      bVar1 = true;
    }
    else {
      bVar1 = false;
    }
    if (!bVar1) {
      pcVar3 = c_str(this);
      iVar2 = length(this);
                    /* Unresolved local var: int32 thisPos@[???] */
      for (local_10 = pos; local_10 <= iVar2 - patLength; local_10 = local_10 + 1) {
        iVar4 = memcmp(pcVar3 + local_10,pat,patLength);
        if (iVar4 == 0) {
          return local_10;
        }
      }
    }
  }
  return -1;
}

// Address: 0x8098464
// Name: CharString::find
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:433
// Evidence: ev_599cc7c8c269fd4a1ef734d4fa271798e06edd96dfaf1064572ea27d9d8e795f
/* DWARF original prototype: int32 find(CharString * this, CharString * pat) */

int32 __thiscall CharString::find(CharString *this,CharString *pat)

{
  int32 iVar1;
  char *pat_00;
  
  iVar1 = length(pat);
  pat_00 = c_str(pat);
  iVar1 = find(this,0,pat_00,iVar1);
  return iVar1;
}

// Address: 0x80984a4
// Name: CharString::find
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:438
// Evidence: ev_95c7d468d84e4ed6687010580f960f850f883b0aeca139429125e55385cc7c5c
/* DWARF original prototype: int32 find(CharString * this, int32 pos, CharString * pat) */

int32 __thiscall CharString::find(CharString *this,int32 pos,CharString *pat)

{
  int32 iVar1;
  char *pat_00;
  
  iVar1 = length(pat);
  pat_00 = c_str(pat);
  iVar1 = find(this,pos,pat_00,iVar1);
  return iVar1;
}

// Address: 0x80984e4
// Name: CharString::find
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:443
// Evidence: ev_b6046c4824275227f93d632ae8a8b3ea8de73e3a2b4c07ad48c10291b978e7ea
/* DWARF original prototype: int32 find(CharString * this, char pat) */

int32 __thiscall CharString::find(CharString *this,char pat)

{
  int32 iVar1;
  
  iVar1 = find(this,0,pat);
  return iVar1;
}

// Address: 0x809850e
// Name: CharString::find
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:448
// Evidence: ev_51b7c10a05a6347e0f082dc9f210e81cdcaacda62bedf0bb11737b602de26acc
/* DWARF original prototype: int32 find(CharString * this, int32 pos, char pat) */

int32 __thiscall CharString::find(CharString *this,int32 pos,char pat)

{
  bool bVar1;
  int32 iVar2;
  char *pcVar3;
  int32 local_10;
  
                    /* Unresolved local var: char * strBuf@[???]
                       Unresolved local var: int32 endPos@[???] */
  if (pat != '\0') {
    if ((pos < 0) || (iVar2 = length(this), iVar2 <= pos)) {
      bVar1 = true;
    }
    else {
      bVar1 = false;
    }
    if (!bVar1) {
      pcVar3 = c_str(this);
      iVar2 = length(this);
                    /* Unresolved local var: int32 thisPos@[???] */
      for (local_10 = pos; local_10 <= iVar2 + -1; local_10 = local_10 + 1) {
        if (pcVar3[pos] == pat) {
          return local_10;
        }
      }
    }
  }
  return -1;
}

// Address: 0x80985a6
// Name: CharString::rfind
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:468
// Evidence: ev_c2c3730383b56c49997cac8c425f51244997759428479013577f088252cf7945
/* DWARF original prototype: int32 rfind(CharString * this, char * pat) */

int32 __thiscall CharString::rfind(CharString *this,char *pat)

{
  size_t patLength;
  int32 iVar1;
  
                    /* Unresolved local var: int32 patLength@[???] */
  patLength = strlen(pat);
  iVar1 = length(this);
  iVar1 = rfind(this,iVar1 - patLength,pat,patLength);
  return iVar1;
}

// Address: 0x80985e8
// Name: CharString::rfind
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:474
// Evidence: ev_4c3f11b9dfcdf10a95d8c66b3429779df3d674b7cb1d0b8a6735471372ad992f
/* DWARF original prototype: int32 rfind(CharString * this, int32 pos, char * pat) */

int32 __thiscall CharString::rfind(CharString *this,int32 pos,char *pat)

{
  size_t patLength;
  int32 iVar1;
  
  patLength = strlen(pat);
  iVar1 = rfind(this,pos,pat,patLength);
  return iVar1;
}

// Address: 0x8098618
// Name: CharString::rfind
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:479
// Evidence: ev_1c98fea0d37539df1f27f65b79af34a07486180c94e027951fec7bdb12366596
/* DWARF original prototype: int32 rfind(CharString * this, char * pat, int32 patLength) */

int32 __thiscall CharString::rfind(CharString *this,char *pat,int32 patLength)

{
  int32 iVar1;
  
  iVar1 = length(this);
  iVar1 = rfind(this,iVar1 - patLength,pat,patLength);
  return iVar1;
}

// Address: 0x809864c
// Name: CharString::rfind
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:484
// Evidence: ev_2eb1274f7c99949dcf7367cec1934c6d13706f268ec87a2ac493ae4e765a380c
/* DWARF original prototype: int32 rfind(CharString * this, int32 pos, char * pat, int32 patLength)
    */

int32 __thiscall CharString::rfind(CharString *this,int32 pos,char *pat,int32 patLength)

{
  bool bVar1;
  int32 iVar2;
  char *pcVar3;
  int iVar4;
  int32 local_10;
  
                    /* Unresolved local var: char * strBuf@[???] */
  if (patLength != 0) {
    if ((pos < 0) || (iVar2 = length(this), iVar2 - pos < patLength)) {
      bVar1 = true;
    }
    else {
      bVar1 = false;
    }
    if (!bVar1) {
      pcVar3 = c_str(this);
                    /* Unresolved local var: int32 thisPos@[???] */
      for (local_10 = pos; -1 < local_10; local_10 = local_10 + -1) {
        iVar4 = memcmp(pcVar3 + local_10,pat,patLength);
        if (iVar4 == 0) {
          return local_10;
        }
      }
    }
  }
  return -1;
}

// Address: 0x80986e4
// Name: CharString::rfind
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:503
// Evidence: ev_904f92fa0fc515ec55db6ca016d572490c1fd2a842fd5c63cc1cb73de412f352
/* DWARF original prototype: int32 rfind(CharString * this, CharString * pat) */

int32 __thiscall CharString::rfind(CharString *this,CharString *pat)

{
  int32 iVar1;
  char *pat_00;
  int32 iVar2;
  
                    /* Unresolved local var: int32 patLength@[???] */
  iVar1 = length(pat);
  pat_00 = c_str(pat);
  iVar2 = length(this);
  iVar1 = rfind(this,iVar2 - iVar1,pat_00,iVar1);
  return iVar1;
}

// Address: 0x8098734
// Name: CharString::rfind
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:509
// Evidence: ev_f39ed201bddef98ee85ccb14169ea0565572941a17249bb1a8a85d3cc3e31112
/* DWARF original prototype: int32 rfind(CharString * this, int32 pos, CharString * pat) */

int32 __thiscall CharString::rfind(CharString *this,int32 pos,CharString *pat)

{
  int32 iVar1;
  char *pat_00;
  
  iVar1 = length(pat);
  pat_00 = c_str(pat);
  iVar1 = rfind(this,pos,pat_00,iVar1);
  return iVar1;
}

// Address: 0x8098774
// Name: CharString::rfind
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:514
// Evidence: ev_8d1acb4de195ef40a73d95b56f36cd173efc721a39636e1225275556a3c19015
/* DWARF original prototype: int32 rfind(CharString * this, char pat) */

int32 __thiscall CharString::rfind(CharString *this,char pat)

{
  int32 iVar1;
  
  iVar1 = length(this);
  iVar1 = rfind(this,iVar1 + -1,pat);
  return iVar1;
}

// Address: 0x80987ac
// Name: CharString::rfind
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:519
// Evidence: ev_e8b7f2f26b38e37a495f0642650816be34ec52977023539551ee29b99a54912f
/* DWARF original prototype: int32 rfind(CharString * this, int32 pos, char pat) */

int32 __thiscall CharString::rfind(CharString *this,int32 pos,char pat)

{
  bool bVar1;
  int32 iVar2;
  char *pcVar3;
  int32 local_10;
  
                    /* Unresolved local var: char * strBuf@[???] */
  if (pat != '\0') {
    if ((pos < 0) || (iVar2 = length(this), iVar2 <= pos)) {
      bVar1 = true;
    }
    else {
      bVar1 = false;
    }
    if (!bVar1) {
      pcVar3 = c_str(this);
                    /* Unresolved local var: int32 thisPos@[???] */
      for (local_10 = pos; -1 < local_10; local_10 = local_10 + -1) {
        if (pcVar3[local_10] == pat) {
          return local_10;
        }
      }
    }
  }
  return -1;
}

// Address: 0x8098832
// Name: insert
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:538
// Evidence: ev_693a969cbf1eb595327fd62269fe11a851716337a735e8eb83c6b4a8206973a6
CharString * insert(CharString *__return_storage_ptr__,CharString *str,int32 pos,char *src)

{
  size_t srcLength;
  
  srcLength = strlen(src);
  insert(__return_storage_ptr__,str,pos,src,srcLength);
  return __return_storage_ptr__;
}

// Address: 0x809887e
// Name: insert
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:543
// Evidence: ev_b3e4449056db3b54e431f89c5768877e2b581c03611d3b5abe33908bd0527bca
CharString *
insert(CharString *__return_storage_ptr__,CharString *str,int32 pos,char *src,int32 srcLength)

{
  int32 iVar1;
  CharStringData *this;
  char *pcVar2;
  char *pcVar3;
  
                    /* Unresolved local var: CharStringData * newData@[???] */
  if (-1 < pos) {
    iVar1 = CharString::length(str);
    if (pos <= iVar1) {
      iVar1 = CharString::length(str);
      if (iVar1 == 0) {
        CharString::CharString(__return_storage_ptr__,src,srcLength);
      }
      else if (srcLength == 0) {
        CharString::CharString(__return_storage_ptr__,str);
      }
      else {
        iVar1 = CharString::length(str);
        this = CharStringData::createTerminated(iVar1 + srcLength);
        pcVar2 = CharString::c_str(str);
        pcVar3 = CharStringData::getBuffer(this);
        memcpy(pcVar3,pcVar2,pos);
        pcVar2 = CharStringData::getBuffer(this);
        memcpy(pcVar2 + pos,src,srcLength);
        iVar1 = CharString::length(str);
        pcVar2 = CharString::c_str(str);
        pcVar3 = CharStringData::getBuffer(this);
        memcpy(pcVar3 + pos + srcLength,pcVar2 + pos,iVar1 - pos);
        CharString::CharString(__return_storage_ptr__,this);
      }
      return __return_storage_ptr__;
    }
  }
                    /* WARNING: Subroutine does not return */
  __assert_fail("0 <= pos && pos <= str.length()","../../Include/Core/Strings.cpp",0x220,
                "CharString insert(const CharString&, int32, const char*, int32)");
}

// Address: 0x80989e2
// Name: insert
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:563
// Evidence: ev_3e6f81aaae7d4a8c47351781055cb47e12ee229e99b20291c7fcaaad8f1fd3bc
CharString * insert(CharString *__return_storage_ptr__,CharString *str,int32 pos,CharString *src)

{
  int32 iVar1;
  char *src_00;
  
  iVar1 = CharString::length(str);
  if (iVar1 == 0) {
    CharString::CharString(__return_storage_ptr__,src);
  }
  else {
    iVar1 = CharString::length(src);
    if (iVar1 == 0) {
      CharString::CharString(__return_storage_ptr__,str);
    }
    else {
      iVar1 = CharString::length(src);
      src_00 = CharString::c_str(src);
      insert(__return_storage_ptr__,str,pos,src_00,iVar1);
    }
  }
  return __return_storage_ptr__;
}

// Address: 0x8098a88
// Name: insert
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:574
// Evidence: ev_f1248d169a374c6fb4ec73c072dbe2acf6839ebe4a2a602a3a5cd1e611566b80
CharString * insert(CharString *__return_storage_ptr__,CharString *str,int32 pos,char src)

{
  int32 iVar1;
  CharStringData *this;
  char *pcVar2;
  char *pcVar3;
  
                    /* Unresolved local var: CharStringData * newData@[???] */
  if (-1 < pos) {
    iVar1 = CharString::length(str);
    if (pos <= iVar1) {
      iVar1 = CharString::length(str);
      if (iVar1 == 0) {
        CharString::CharString(__return_storage_ptr__,src);
      }
      else if (src == '\0') {
        CharString::CharString(__return_storage_ptr__,str);
      }
      else {
        iVar1 = CharString::length(str);
        this = CharStringData::createTerminated(iVar1 + 1);
        pcVar2 = CharString::c_str(str);
        pcVar3 = CharStringData::getBuffer(this);
        memcpy(pcVar3,pcVar2,pos);
        pcVar2 = CharStringData::getBuffer(this);
        pcVar2[pos] = src;
        iVar1 = CharString::length(str);
        pcVar2 = CharString::c_str(str);
        pcVar3 = CharStringData::getBuffer(this);
        memcpy(pcVar3 + pos + 1,pcVar2 + pos,iVar1 - pos);
        CharString::CharString(__return_storage_ptr__,this);
      }
      return __return_storage_ptr__;
    }
  }
                    /* WARNING: Subroutine does not return */
  __assert_fail("0 <= pos && pos <= str.length()","../../Include/Core/Strings.cpp",0x23f,
                "CharString insert(const CharString&, int32, char)");
}

// Address: 0x8098bd9
// Name: remove
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:594
// Evidence: ev_fde4878c77007490c32801c5ad4cd6fa4f422ec0ca9f7c7c12959286a21634d0
CharString * remove(CharString *__return_storage_ptr__,CharString *str,int32 pos,int32 removeLength)

{
  int32 iVar1;
  CharStringData *this;
  char *pcVar2;
  char *pcVar3;
  
                    /* Unresolved local var: CharStringData * newData@[???] */
  if (-1 < pos) {
    iVar1 = CharString::length(str);
    if (pos <= iVar1) {
      if (-1 < removeLength) {
        iVar1 = CharString::length(str);
        if (pos + removeLength <= iVar1) {
          if (removeLength == 0) {
            CharString::CharString(__return_storage_ptr__,str);
          }
          else {
            iVar1 = CharString::length(str);
            if (iVar1 == removeLength) {
              CharString::CharString(__return_storage_ptr__);
            }
            else {
              iVar1 = CharString::length(str);
              this = CharStringData::createTerminated(iVar1 - removeLength);
              pcVar2 = CharString::c_str(str);
              pcVar3 = CharStringData::getBuffer(this);
              memcpy(pcVar3,pcVar2,pos);
              iVar1 = CharString::length(str);
              pcVar2 = CharString::c_str(str);
              pcVar3 = CharStringData::getBuffer(this);
              memcpy(pcVar3 + pos,pcVar2 + pos + removeLength,(iVar1 - pos) - removeLength);
              CharString::CharString(__return_storage_ptr__,this);
            }
          }
          return __return_storage_ptr__;
        }
      }
                    /* WARNING: Subroutine does not return */
      __assert_fail("0 <= removeLength && pos + removeLength <= str.length()",
                    "../../Include/Core/Strings.cpp",0x254,
                    "CharString remove(const CharString&, int32, int32)");
    }
  }
                    /* WARNING: Subroutine does not return */
  __assert_fail("0 <= pos && pos <= str.length()","../../Include/Core/Strings.cpp",0x253,
                "CharString remove(const CharString&, int32, int32)");
}

// Address: 0x8098d4e
// Name: replace
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:614
// Evidence: ev_160cd4be9a3040455760d60a1eb53e214ed50315bbfd12eb5d2485305c324f2c
CharString * replace(CharString *__return_storage_ptr__,CharString *str,char pat,char target)

{
  int32 iVar1;
  CharStringData *this;
  char *pcVar2;
  char *pcVar3;
  int local_10;
  
                    /* Unresolved local var: CharStringData * newData@[???]
                       Unresolved local var: char * newBuffer@[???]
                       Unresolved local var: char * strBuffer@[???]
                       Unresolved local var: int32 strLength@[???] */
  if (pat == '\0') {
                    /* WARNING: Subroutine does not return */
    __assert_fail("pat != 0","../../Include/Core/Strings.cpp",0x267,
                  "CharString replace(const CharString&, char, char)");
  }
  if (target == '\0') {
                    /* WARNING: Subroutine does not return */
    __assert_fail("target != 0","../../Include/Core/Strings.cpp",0x268,
                  "CharString replace(const CharString&, char, char)");
  }
  iVar1 = CharString::length(str);
  if (iVar1 == 0) {
    CharString::CharString(__return_storage_ptr__);
  }
  else {
    iVar1 = CharString::length(str);
    this = CharStringData::createTerminated(iVar1);
    pcVar2 = CharStringData::getBuffer(this);
    pcVar3 = CharString::c_str(str);
    iVar1 = CharString::length(str);
                    /* Unresolved local var: int32 i@[???] */
    for (local_10 = 0; local_10 < iVar1; local_10 = local_10 + 1) {
      if (pcVar3[local_10] == pat) {
        pcVar2[local_10] = target;
      }
      else {
        pcVar2[local_10] = pcVar3[local_10];
      }
    }
    CharString::CharString(__return_storage_ptr__,this);
  }
  return __return_storage_ptr__;
}

// Address: 0x8098e7f
// Name: replace
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:639
// Evidence: ev_d620894e2cc77adff9b7a5001e80106c9811703fe8e0f3d06b7ef40d0bfc0be6
CharString * replace(CharString *__return_storage_ptr__,CharString *str,char *pat,char *target)

{
  size_t targetLength;
  size_t patLength;
  
  targetLength = strlen(target);
  patLength = strlen(pat);
  replace(__return_storage_ptr__,str,pat,patLength,target,targetLength);
  return __return_storage_ptr__;
}

// Address: 0x8098ede
// Name: replace
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:645
// Evidence: ev_91a5433d53bb58944384558c7723c2c70f182fa320420ca598c1ce511d2a142d
CharString *
replace(CharString *__return_storage_ptr__,CharString *str,char *pat,int32 patLength,char *target,
       int32 targetLength)

{
  char *pcVar1;
  int32 iVar2;
  int iVar3;
  CharStringData *this;
  char *pcVar4;
  int local_30;
  int local_18;
  int local_14;
  int local_10;
  
                    /* Unresolved local var: char * strBuffer@[???]
                       Unresolved local var: int32 strLength@[???]
                       Unresolved local var: int32 replaceCount@[???]
                       Unresolved local var: int32 wordDelta@[???]
                       Unresolved local var: int32 nowLength@[???]
                       Unresolved local var: int32 newLength@[???]
                       Unresolved local var: CharStringData * newData@[???]
                       Unresolved local var: char * newBuffer@[???] */
  if (patLength == 0) {
    CharString::CharString(__return_storage_ptr__,str);
  }
  else {
    pcVar1 = CharString::c_str(str);
    iVar2 = CharString::length(str);
    local_30 = 0;
                    /* Unresolved local var: int32 i@[???] */
    local_18 = 0;
    while (local_18 <= iVar2 - patLength) {
      iVar3 = memcmp(pcVar1 + local_18,pat,patLength);
      if (iVar3 == 0) {
        local_30 = local_30 + 1;
        local_18 = local_18 + patLength;
      }
      else {
        local_18 = local_18 + 1;
      }
    }
    if (local_30 == 0) {
      CharString::CharString(__return_storage_ptr__,str);
    }
    else {
      iVar3 = (targetLength - patLength) * local_30 + iVar2;
      if (iVar3 != 0) {
        this = CharStringData::createTerminated(iVar3);
        pcVar4 = CharStringData::getBuffer(this);
                    /* Unresolved local var: int32 i@[???]
                       Unresolved local var: int32 ni@[???] */
        local_14 = 0;
        local_10 = 0;
        while (local_14 < iVar2) {
          if ((iVar2 - patLength < local_14) ||
             (iVar3 = memcmp(pcVar1 + local_14,pat,patLength), iVar3 != 0)) {
            pcVar4[local_10] = pcVar1[local_14];
            local_10 = local_10 + 1;
            local_14 = local_14 + 1;
          }
          else {
            memcpy(pcVar4 + local_10,target,targetLength);
            local_14 = local_14 + patLength;
            local_10 = local_10 + targetLength;
          }
        }
        CharString::CharString(__return_storage_ptr__,this);
        return __return_storage_ptr__;
      }
      CharString::CharString(__return_storage_ptr__);
    }
  }
  return __return_storage_ptr__;
}

// Address: 0x8099097
// Name: replace
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:702
// Evidence: ev_a16b6fc44af8bfa0cc49c0994d64a6b9f9ef318da41487d41e6f2ef5a65a7b05
CharString *
replace(CharString *__return_storage_ptr__,CharString *str,CharString *pat,CharString *target)

{
  int32 targetLength;
  char *target_00;
  int32 patLength;
  char *pat_00;
  
  targetLength = CharString::length(target);
  target_00 = CharString::c_str(target);
  patLength = CharString::length(pat);
  pat_00 = CharString::c_str(pat);
  replace(__return_storage_ptr__,str,pat_00,patLength,target_00,targetLength);
  return __return_storage_ptr__;
}

// Address: 0x8099112
// Name: left
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:707
// Evidence: ev_fed2aaa644ec22e15188412443e4d1112ffc56381bb7a2e4db3d78d5ad0c26c8
CharString * left(CharString *__return_storage_ptr__,CharString *str,int32 length)

{
  int32 iVar1;
  char *src;
  
  if (length < 0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("0 <= length","../../Include/Core/Strings.cpp",0x2c4,
                  "CharString left(const CharString&, int32)");
  }
  iVar1 = CharString::length(str);
  if (length < iVar1) {
    src = CharString::c_str(str);
    CharString::CharString(__return_storage_ptr__,src,length);
  }
  else {
    CharString::CharString(__return_storage_ptr__,str);
  }
  return __return_storage_ptr__;
}

// Address: 0x809919c
// Name: mid
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:716
// Evidence: ev_723b10265e813ef973f44546d0765a982da286493d687156f2fddfd70b48bc91
CharString * mid(CharString *__return_storage_ptr__,CharString *str,int32 start)

{
  int32 iVar1;
  char *pcVar2;
  
  if (start < 0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("0 <= start","../../Include/Core/Strings.cpp",0x2cd,
                  "CharString mid(const CharString&, int32)");
  }
  if (start == 0) {
    CharString::CharString(__return_storage_ptr__,str);
  }
  else {
    iVar1 = CharString::length(str);
    if (start < iVar1) {
      iVar1 = CharString::length(str);
      pcVar2 = CharString::c_str(str);
      CharString::CharString(__return_storage_ptr__,pcVar2 + start,iVar1 - start);
    }
    else {
      CharString::CharString(__return_storage_ptr__);
    }
  }
  return __return_storage_ptr__;
}

// Address: 0x809924c
// Name: mid
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:728
// Evidence: ev_49c5f6510beebed73c14537bdb8dc25f0a5227c5b866f6514d8b62cf5bf0f14c
CharString * mid(CharString *__return_storage_ptr__,CharString *str,int32 start,int32 length)

{
  int32 iVar1;
  char *pcVar2;
  
  if (start < 0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("0 <= start","../../Include/Core/Strings.cpp",0x2d9,
                  "CharString mid(const CharString&, int32, int32)");
  }
  if (length < 0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("0 <= length","../../Include/Core/Strings.cpp",0x2da,
                  "CharString mid(const CharString&, int32, int32)");
  }
  iVar1 = CharString::length(str);
  if (start < iVar1) {
    iVar1 = CharString::length(str);
    if (iVar1 < start + length) {
      iVar1 = CharString::length(str);
      length = iVar1 - start;
    }
    pcVar2 = CharString::c_str(str);
    CharString::CharString(__return_storage_ptr__,pcVar2 + start,length);
  }
  else {
    CharString::CharString(__return_storage_ptr__);
  }
  return __return_storage_ptr__;
}

// Address: 0x8099335
// Name: right
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:742
// Evidence: ev_17dc83aafe9654bcee3a53bfabfbbff78bd125329985bfc35d9a709c961466e6
CharString * right(CharString *__return_storage_ptr__,CharString *str,int32 length)

{
  int32 iVar1;
  char *pcVar2;
  
  if (length < 0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("0 <= length","../../Include/Core/Strings.cpp",0x2e7,
                  "CharString right(const CharString&, int32)");
  }
  iVar1 = CharString::length(str);
  if (length < iVar1) {
    pcVar2 = CharString::c_str(str);
    iVar1 = CharString::length(str);
    CharString::CharString(__return_storage_ptr__,pcVar2 + (iVar1 - length),length);
  }
  else {
    CharString::CharString(__return_storage_ptr__,str);
  }
  return __return_storage_ptr__;
}

// Address: 0x80993dc
// Name: lower
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:751
// Evidence: ev_a52e6dfa7109c0e05b8f9e352f97c814befe050c81f587aafbbd7977aaa7dded
CharString * lower(CharString *__return_storage_ptr__,CharString *str)

{
  int32 iVar1;
  CharStringData *this;
  char *pcVar2;
  char *pcVar3;
  int iVar4;
  int local_10;
  
                    /* Unresolved local var: CharStringData * newData@[???]
                       Unresolved local var: char * strBuf@[???]
                       Unresolved local var: char * newBuf@[???] */
  iVar1 = CharString::length(str);
  if (iVar1 == 0) {
    CharString::CharString(__return_storage_ptr__);
  }
  else {
    iVar1 = CharString::length(str);
    this = CharStringData::createTerminated(iVar1);
    pcVar2 = CharString::c_str(str);
    pcVar3 = CharStringData::getBuffer(this);
                    /* Unresolved local var: int32 i@[???] */
    local_10 = 0;
    while( true ) {
      iVar1 = CharString::length(str);
      if (iVar1 <= local_10) break;
      iVar4 = tolower((int)pcVar2[local_10]);
      pcVar3[local_10] = (char)iVar4;
      local_10 = local_10 + 1;
    }
    CharString::CharString(__return_storage_ptr__,this);
  }
  return __return_storage_ptr__;
}

// Address: 0x809949a
// Name: upper
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:769
// Evidence: ev_2d61c975b45e7cc5fe1e356e4c799e25d97c3ffe76e3b462cc99d54842e91a43
CharString * upper(CharString *__return_storage_ptr__,CharString *str)

{
  int32 iVar1;
  CharStringData *this;
  char *pcVar2;
  char *pcVar3;
  int iVar4;
  int local_10;
  
                    /* Unresolved local var: CharStringData * newData@[???]
                       Unresolved local var: char * strBuf@[???]
                       Unresolved local var: char * newBuf@[???] */
  iVar1 = CharString::length(str);
  if (iVar1 == 0) {
    CharString::CharString(__return_storage_ptr__);
  }
  else {
    iVar1 = CharString::length(str);
    this = CharStringData::createTerminated(iVar1);
    pcVar2 = CharString::c_str(str);
    pcVar3 = CharStringData::getBuffer(this);
                    /* Unresolved local var: int32 i@[???] */
    local_10 = 0;
    while( true ) {
      iVar1 = CharString::length(str);
      if (iVar1 <= local_10) break;
      iVar4 = toupper((int)pcVar2[local_10]);
      pcVar3[local_10] = (char)iVar4;
      local_10 = local_10 + 1;
    }
    CharString::CharString(__return_storage_ptr__,this);
  }
  return __return_storage_ptr__;
}

// Address: 0x8099558
// Name: reverse
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:787
// Evidence: ev_f51a6a1096f1b95085959f1dc6cbae2142883fdbb34cdc1ecc5067a3945c4c3a
CharString * reverse(CharString *__return_storage_ptr__,CharString *str)

{
  int32 iVar1;
  CharStringData *this;
  char *pcVar2;
  char *pcVar3;
  int32 iVar4;
  int local_10;
  
                    /* Unresolved local var: CharStringData * newData@[???]
                       Unresolved local var: int32 strLength@[???]
                       Unresolved local var: char * strBuf@[???]
                       Unresolved local var: char * newBuf@[???] */
  iVar1 = CharString::length(str);
  if (iVar1 == 0) {
    CharString::CharString(__return_storage_ptr__);
  }
  else {
    iVar1 = CharString::length(str);
    this = CharStringData::createTerminated(iVar1);
    iVar1 = CharString::length(str);
    pcVar2 = CharString::c_str(str);
    pcVar3 = CharStringData::getBuffer(this);
                    /* Unresolved local var: int32 i@[???] */
    local_10 = 0;
    while( true ) {
      iVar4 = CharString::length(str);
      if (iVar4 <= local_10) break;
      pcVar3[local_10] = pcVar2[(iVar1 - local_10) + -1];
      local_10 = local_10 + 1;
    }
    CharString::CharString(__return_storage_ptr__,this);
  }
  return __return_storage_ptr__;
}

// Address: 0x8099623
// Name: trimLeft
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:806
// Evidence: ev_5249307746faa801f1dbc3036ef1f52c196c46b5da24d2e23f146c86f6793621
CharString * trimLeft(CharString *__return_storage_ptr__,CharString *str)

{
  int32 iVar1;
  char *pcVar2;
  int iVar3;
  CharStringData *this;
  char *__dest;
  int local_24;
  
                    /* Unresolved local var: char * strBuf@[???]
                       Unresolved local var: int32 endPos@[???] */
  iVar1 = CharString::length(str);
  if (iVar1 == 0) {
    CharString::CharString(__return_storage_ptr__);
  }
  else {
    pcVar2 = CharString::c_str(str);
    iVar1 = CharString::length(str);
                    /* Unresolved local var: int32 pos@[???] */
    for (local_24 = 0; local_24 <= iVar1 + -1; local_24 = local_24 + 1) {
      iVar3 = isspace((int)pcVar2[local_24]);
      if (iVar3 == 0) {
                    /* Unresolved local var: CharStringData * newData@[???] */
        if (local_24 == 0) {
          CharString::CharString(__return_storage_ptr__,str);
          return __return_storage_ptr__;
        }
        iVar1 = CharString::length(str);
        this = CharStringData::createTerminated(iVar1 - local_24);
        iVar1 = CharString::length(str);
        __dest = CharStringData::getBuffer(this);
        memcpy(__dest,pcVar2 + local_24,iVar1 - local_24);
        CharString::CharString(__return_storage_ptr__,this);
        return __return_storage_ptr__;
      }
    }
    CharString::CharString(__return_storage_ptr__);
  }
  return __return_storage_ptr__;
}

// Address: 0x809973a
// Name: trimRight
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:830
// Evidence: ev_e8d13549d71d40361fdbb512313c7b2a166870f3f54fdd2f5b3cc0f362894595
CharString * trimRight(CharString *__return_storage_ptr__,CharString *str)

{
  int32 iVar1;
  char *__src;
  int iVar2;
  CharStringData *this;
  char *__dest;
  int local_14;
  
                    /* Unresolved local var: char * strBuf@[???]
                       Unresolved local var: int32 endPos@[???] */
  iVar1 = CharString::length(str);
  if (iVar1 == 0) {
    CharString::CharString(__return_storage_ptr__);
  }
  else {
    __src = CharString::c_str(str);
    iVar1 = CharString::length(str);
                    /* Unresolved local var: int32 pos@[???] */
    for (local_14 = iVar1 + -1; -1 < local_14; local_14 = local_14 + -1) {
      iVar2 = isspace((int)__src[local_14]);
      if (iVar2 == 0) {
                    /* Unresolved local var: CharStringData * newData@[???] */
        if (local_14 == iVar1 + -1) {
          CharString::CharString(__return_storage_ptr__,str);
          return __return_storage_ptr__;
        }
        this = CharStringData::createTerminated(local_14 + 1);
        __dest = CharStringData::getBuffer(this);
        memcpy(__dest,__src,local_14 + 1);
        CharString::CharString(__return_storage_ptr__,this);
        return __return_storage_ptr__;
      }
    }
    CharString::CharString(__return_storage_ptr__);
  }
  return __return_storage_ptr__;
}

// Address: 0x809983a
// Name: trim
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:854
// Evidence: ev_fc7becf6d0d694746e236967048ef0f4c82b97bccf59c7d3155a32ab2442528b
CharString * trim(CharString *__return_storage_ptr__,CharString *str)

{
  CharString *str_00;
  CharString local_10;
  
  trimRight(&local_10,str);
  str_00 = &local_10;
  trimLeft(__return_storage_ptr__,str_00);
  CharString::~CharString(&local_10,(int)str_00);
  return __return_storage_ptr__;
}

// Address: 0x809988a
// Name: CharString::concat
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:859
// Evidence: ev_856f35cce309b0b01ba35bdfc83ac3a15e869eeae5e7d66243f9e1020f217fd2
CharString * CharString::concat(CharString *__return_storage_ptr__,char *src1,char *src2)

{
  size_t len2;
  size_t len1;
  
  len2 = strlen(src2);
  len1 = strlen(src1);
  concat(__return_storage_ptr__,src1,len1,src2,len2);
  return __return_storage_ptr__;
}

// Address: 0x80998e2
// Name: CharString::concat
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:864
// Evidence: ev_1246c8fd0b48c82cb6e95373a62d2d12d5015119ecb7d11cdec41863ca5967f9
CharString *
CharString::concat(CharString *__return_storage_ptr__,char *src1,int32 len1,char *src2,int32 len2)

{
  CharStringData *this;
  char *pcVar1;
  
                    /* Unresolved local var: CharStringData * newData@[???] */
  if (len1 + len2 == 0) {
    CharString(__return_storage_ptr__);
  }
  else {
    this = CharStringData::createTerminated(len1 + len2);
    pcVar1 = CharStringData::getBuffer(this);
    memcpy(pcVar1,src1,len1);
    pcVar1 = CharStringData::getBuffer(this);
    memcpy(pcVar1 + len1,src2,len2);
    CharString(__return_storage_ptr__,this);
  }
  return __return_storage_ptr__;
}

// Address: 0x8099980
// Name: CharString::concat
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:877
// Evidence: ev_94eb75d967e10dd403a6699ea798287d502ac346f83ab725e74ab6b2391bcfb2
CharString * CharString::concat(CharString *__return_storage_ptr__,CharString *src1,char *src2)

{
  size_t len2;
  
  len2 = strlen(src2);
  concat(__return_storage_ptr__,src1,src2,len2);
  return __return_storage_ptr__;
}

// Address: 0x80999c6
// Name: CharString::concat
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:882
// Evidence: ev_c35d1071b5575de0581631eb94a66264a8c9235e3ebf24bdeaea99c0f536eb1b
CharString *
CharString::concat(CharString *__return_storage_ptr__,CharString *src1,char *src2,int32 len2)

{
  int32 iVar1;
  char *src1_00;
  
  iVar1 = length(src1);
  if (iVar1 == 0) {
    CharString(__return_storage_ptr__,src2,len2);
  }
  else if (len2 == 0) {
    CharString(__return_storage_ptr__,src1);
  }
  else {
    iVar1 = length(src1);
    src1_00 = c_str(src1);
    concat(__return_storage_ptr__,src1_00,iVar1,src2,len2);
  }
  return __return_storage_ptr__;
}

// Address: 0x8099a66
// Name: CharString::concat
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:893
// Evidence: ev_374778b003bc2e7a1dd9bbfab1e154d464485dd7c88eb28f661669602504357c
CharString *
CharString::concat(CharString *__return_storage_ptr__,CharString *src1,CharString *src2)

{
  int32 iVar1;
  char *src2_00;
  int32 len1;
  char *src1_00;
  
  iVar1 = length(src1);
  if (iVar1 == 0) {
    CharString(__return_storage_ptr__,src2);
  }
  else {
    iVar1 = length(src2);
    if (iVar1 == 0) {
      CharString(__return_storage_ptr__,src1);
    }
    else {
      iVar1 = length(src2);
      src2_00 = c_str(src2);
      len1 = length(src1);
      src1_00 = c_str(src1);
      concat(__return_storage_ptr__,src1_00,len1,src2_00,iVar1);
    }
  }
  return __return_storage_ptr__;
}

// Address: 0x8099b28
// Name: CharString::concat
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:904
// Evidence: ev_d0d7c02c0d3c6854c2d058a3c1b2216c97f5ffc1c4c49138848519e19abcdc94
CharString * CharString::concat(CharString *__return_storage_ptr__,CharString *src1,char src2)

{
  int32 iVar1;
  CharStringData *this;
  size_t __n;
  char *pcVar2;
  char *__dest;
  
                    /* Unresolved local var: CharStringData * newData@[???] */
  iVar1 = length(src1);
  if (iVar1 == 0) {
    CharString(__return_storage_ptr__,src2);
  }
  else if (src2 == '\0') {
    CharString(__return_storage_ptr__,src1);
  }
  else {
    iVar1 = length(src1);
    this = CharStringData::createTerminated(iVar1 + 1);
    __n = length(src1);
    pcVar2 = c_str(src1);
    __dest = CharStringData::getBuffer(this);
    memcpy(__dest,pcVar2,__n);
    pcVar2 = CharStringData::getBuffer(this);
    iVar1 = length(src1);
    pcVar2[iVar1] = src2;
    CharString(__return_storage_ptr__,this);
  }
  return __return_storage_ptr__;
}

// Address: 0x8099c10
// Name: CharString::concat
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:920
// Evidence: ev_28c831a62d2349448f0ff58c86a4c9c8eeb83870d3f275a21ca974f8b92824ce
CharString * CharString::concat(CharString *__return_storage_ptr__,char *src1,CharString *src2)

{
  size_t len1;
  
  len1 = strlen(src1);
  concat(__return_storage_ptr__,src1,len1,src2);
  return __return_storage_ptr__;
}

// Address: 0x8099c56
// Name: CharString::concat
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:925
// Evidence: ev_f9b6f8b1c2f21fb41c370a152a18e81971d0a8a542198ec43c821b7922fd1404
CharString *
CharString::concat(CharString *__return_storage_ptr__,char *src1,int32 len1,CharString *src2)

{
  int32 iVar1;
  char *src2_00;
  
  if (len1 == 0) {
    CharString(__return_storage_ptr__,src2);
  }
  else {
    iVar1 = length(src2);
    if (iVar1 == 0) {
      CharString(__return_storage_ptr__,src1,len1);
    }
    else {
      iVar1 = length(src2);
      src2_00 = c_str(src2);
      concat(__return_storage_ptr__,src1,len1,src2_00,iVar1);
    }
  }
  return __return_storage_ptr__;
}

// Address: 0x8099cf6
// Name: CharString::concat
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:936
// Evidence: ev_465532451d7804d630ec5ffacfca372d695b21ade412cd059a1398d2533bb94d
CharString * CharString::concat(CharString *__return_storage_ptr__,char src1,CharString *src2)

{
  int32 iVar1;
  CharStringData *this;
  char *pcVar2;
  size_t __n;
  char *pcVar3;
  
                    /* Unresolved local var: CharStringData * newData@[???] */
  if (src1 == '\0') {
    CharString(__return_storage_ptr__,src2);
  }
  else {
    iVar1 = length(src2);
    if (iVar1 == 0) {
      CharString(__return_storage_ptr__,src1);
    }
    else {
      iVar1 = length(src2);
      this = CharStringData::createTerminated(iVar1 + 1);
      pcVar2 = CharStringData::getBuffer(this);
      *pcVar2 = src1;
      __n = length(src2);
      pcVar2 = c_str(src2);
      pcVar3 = CharStringData::getBuffer(this);
      memcpy(pcVar3 + 1,pcVar2,__n);
      CharString(__return_storage_ptr__,this);
    }
  }
  return __return_storage_ptr__;
}

// Address: 0x8099dce
// Name: CharString::pattern
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:952
// Evidence: ev_3c48707e5cee9fdcd4b8110664a13f115f3fcd9c4944cbc7327f804bb58626e0
CharString * CharString::pattern(CharString *__return_storage_ptr__,char *pattern,int32 count)

{
  size_t __n;
  CharStringData *this;
  char *local_14;
  int local_10;
  
                    /* Unresolved local var: int32 patternLen@[???]
                       Unresolved local var: CharStringData * newData@[???]
                       Unresolved local var: char * buffer@[???] */
  __n = strlen(pattern);
  if ((__n == 0) || (count < 1)) {
    CharString(__return_storage_ptr__);
  }
  else {
    this = CharStringData::createTerminated(__n * count);
    local_14 = CharStringData::getBuffer(this);
                    /* Unresolved local var: int32 i@[???] */
    for (local_10 = 0; local_10 < count; local_10 = local_10 + 1) {
      memcpy(local_14,pattern,__n);
      local_14 = local_14 + __n;
    }
    CharString(__return_storage_ptr__,this);
  }
  return __return_storage_ptr__;
}

// Address: 0x8099e74
// Name: CharString::format
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:968
// Evidence: ev_f73d7ca6ae22d0418a488cc9e0dc5b39e6d3c0798e45e65d55d5972043a7d703
CharString * CharString::format(CharString *__return_storage_ptr__,char *formatStr,...)

{
  int length;
  CharStringData *this;
  char *buffer;
  
                    /* Unresolved local var: va_list argList@[???]
                       Unresolved local var: int32 length@[???]
                       Unresolved local var: CharStringData * newData@[???] */
  length = vsnprintf((char *)0x0,0,formatStr,&stack0x0000000c);
  if (length == 0) {
    CharString(__return_storage_ptr__);
  }
  else {
    this = CharStringData::create(length);
    buffer = CharStringData::getBuffer(this);
    ss_vsprintf(buffer,length + 1,formatStr,&stack0x0000000c);
    CharString(__return_storage_ptr__,this);
  }
  return __return_storage_ptr__;
}

// Address: 0x8099f18
// Name: CharString::vformat
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:986
// Evidence: ev_c873ee4904af3972937deee7c77f527c2a1aa6f9c7fa93844c37d03ec124e63e
CharString * CharString::vformat(CharString *__return_storage_ptr__,char *formatStr,va_list argList)

{
  int length;
  CharStringData *this;
  char *buffer;
  
                    /* Unresolved local var: int32 length@[???]
                       Unresolved local var: CharStringData * newData@[???] */
  length = vsnprintf((char *)0x0,0,formatStr,argList);
  if (length == 0) {
    CharString(__return_storage_ptr__);
  }
  else {
    this = CharStringData::create(length);
    buffer = CharStringData::getBuffer(this);
    ss_vsprintf(buffer,length + 1,formatStr,argList);
    CharString(__return_storage_ptr__,this);
  }
  return __return_storage_ptr__;
}

// Address: 0x8099fb4
// Name: CharString::tokenize
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1032
// Evidence: ev_080d0f73515fde1ccf91c120b94baae0c9db8566bbc189c098b3d038a6f73770
int32 CharString::tokenize
                (CharString *str,vector<CharString,_std::allocator<CharString>_> *tokenVector)

{
  int32 iVar1;
  
  iVar1 = tokenize(str,tokenVector," \t\n\r",".,",false);
  return iVar1;
}

// Address: 0x8099fe6
// Name: CharString::tokenize
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1038
// Evidence: ev_faef2a53d59ffd583efc82bc73c207ee06f9cfcfa6bff124beaa536ae1d84823
int32 CharString::tokenize
                (CharString *str,vector<CharString,_std::allocator<CharString>_> *tokenVector,
                char *dropDelimiters,char *returnDelimiters,bool isKeepEmptyToken)

{
  bool bVar1;
  CharString *pCVar2;
  CharString local_4c;
  CharString local_48;
  CharString local_44;
  CharString local_40;
  CharString local_3c;
  CharString local_38;
  char *local_34;
  int local_30;
  int local_2c;
  int local_28;
  int local_24;
  char local_1d;
  char *local_1c;
  char *local_18;
  int local_14;
  int local_10;
  
                    /* Unresolved local var: char * strBuf@[???]
                       Unresolved local var: int32 strLen@[???]
                       Unresolved local var: int32 nextTokenStartIdx@[???]
                       Unresolved local var: int32 tokenCount@[???] */
  local_34 = c_str(str);
  local_30 = length(str);
  local_2c = 0;
  local_28 = 0;
                    /* Unresolved local var: int32 i@[???] */
  for (local_24 = 0; local_24 < local_30; local_24 = local_24 + 1) {
                    /* Unresolved local var: char c@[???]
                       Unresolved local var: char * d0@[???]
                       Unresolved local var: char * d1@[???] */
    local_1d = local_34[local_24];
    local_1c = dropDelimiters;
    while( true ) {
      if ((*local_1c == '\0') || (*local_1c == local_1d)) {
        bVar1 = false;
      }
      else {
        bVar1 = true;
      }
      if (!bVar1) break;
      local_1c = local_1c + 1;
    }
    if (*local_1c == '\0') {
      local_18 = returnDelimiters;
      while( true ) {
        if ((*local_18 == '\0') || (*local_18 == local_1d)) {
          bVar1 = false;
        }
        else {
          bVar1 = true;
        }
        if (!bVar1) break;
        local_18 = local_18 + 1;
      }
      if (*local_18 != '\0') {
                    /* Unresolved local var: int32 newLen@[???] */
        local_10 = local_24 - local_2c;
        if (local_10 == 0) {
          if (isKeepEmptyToken) {
            CharString(&local_44);
            pCVar2 = &local_44;
                    /* try { // try from 0809a1c4 to 0809a1c8 has its CatchHandler @ 0809a1cb */
            std::vector<CharString,_std::allocator<CharString>_>::push_back(tokenVector,pCVar2);
            ~CharString(&local_44,(int)pCVar2);
            local_28 = local_28 + 1;
          }
        }
        else {
          mid(&local_40,str,local_2c,local_10);
          pCVar2 = &local_40;
                    /* try { // try from 0809a227 to 0809a22b has its CatchHandler @ 0809a22e */
          std::vector<CharString,_std::allocator<CharString>_>::push_back(tokenVector,pCVar2);
          ~CharString(&local_40,(int)pCVar2);
          local_28 = local_28 + 1;
        }
        CharString(&local_3c,*local_18);
        pCVar2 = &local_3c;
                    /* try { // try from 0809a27d to 0809a281 has its CatchHandler @ 0809a284 */
        std::vector<CharString,_std::allocator<CharString>_>::push_back(tokenVector,pCVar2);
        ~CharString(&local_3c,(int)pCVar2);
        local_28 = local_28 + 1;
        local_2c = local_24 + 1;
      }
    }
    else {
                    /* Unresolved local var: int32 newLen@[???] */
      local_14 = local_24 - local_2c;
      if (local_14 == 0) {
        if (isKeepEmptyToken) {
          CharString(&local_4c);
          pCVar2 = &local_4c;
                    /* try { // try from 0809a0ac to 0809a0b0 has its CatchHandler @ 0809a0b3 */
          std::vector<CharString,_std::allocator<CharString>_>::push_back(tokenVector,pCVar2);
          ~CharString(&local_4c,(int)pCVar2);
          local_28 = local_28 + 1;
        }
      }
      else {
        mid(&local_48,str,local_2c,local_14);
        pCVar2 = &local_48;
                    /* try { // try from 0809a10f to 0809a113 has its CatchHandler @ 0809a116 */
        std::vector<CharString,_std::allocator<CharString>_>::push_back(tokenVector,pCVar2);
        ~CharString(&local_48,(int)pCVar2);
        local_28 = local_28 + 1;
      }
      local_2c = local_24 + 1;
    }
  }
  if (local_2c != local_30) {
    mid(&local_38,str,local_2c,local_30 - local_2c);
    pCVar2 = &local_38;
                    /* try { // try from 0809a309 to 0809a30d has its CatchHandler @ 0809a310 */
    std::vector<CharString,_std::allocator<CharString>_>::push_back(tokenVector,pCVar2);
    ~CharString(&local_38,(int)pCVar2);
    local_28 = local_28 + 1;
  }
  return local_28;
}

// Address: 0x809a348
// Name: CharString::tokenizeNewLine
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1109
// Evidence: ev_e7e614f7c4770d05f2bd903d49754ec4f745179f0d72fa1330289c3cacd03b3b
int32 CharString::tokenizeNewLine
                (CharString *str,vector<CharString,_std::allocator<CharString>_> *tokenVector)

{
  CharString *pCVar1;
  CharString local_38;
  CharString local_34;
  CharString local_30;
  CharString local_2c;
  char *local_28;
  int local_24;
  int local_20;
  int local_1c;
  int local_18;
  int local_14;
  char local_d;
  
                    /* Unresolved local var: char * strBuf@[???]
                       Unresolved local var: int32 strLen@[???]
                       Unresolved local var: int32 nextStartIdx@[???]
                       Unresolved local var: int32 lastNewLineIdx@[???]
                       Unresolved local var: int32 tokenCount@[???] */
  local_28 = c_str(str);
  local_24 = length(str);
  local_20 = 0;
  local_1c = -1;
  local_18 = 0;
                    /* Unresolved local var: int32 i@[???] */
  for (local_14 = 0; local_14 < local_24; local_14 = local_14 + 1) {
                    /* Unresolved local var: char c@[???] */
    local_d = local_28[local_14];
    if (local_d == '\r') {
      mid(&local_38,str,local_20,local_14 - local_20);
      pCVar1 = &local_38;
                    /* try { // try from 0809a3d8 to 0809a3dc has its CatchHandler @ 0809a3df */
      std::vector<CharString,_std::allocator<CharString>_>::push_back(tokenVector,pCVar1);
      ~CharString(&local_38,(int)pCVar1);
      if (local_28[local_14 + 1] == '\n') {
        local_14 = local_14 + 1;
      }
      local_20 = local_14 + 1;
      local_1c = local_14;
    }
    else if (local_d == '\n') {
      mid(&local_34,str,local_20,local_14 - local_20);
      pCVar1 = &local_34;
                    /* try { // try from 0809a465 to 0809a469 has its CatchHandler @ 0809a46c */
      std::vector<CharString,_std::allocator<CharString>_>::push_back(tokenVector,pCVar1);
      ~CharString(&local_34,(int)pCVar1);
      local_20 = local_14 + 1;
      local_1c = local_14;
    }
  }
  if (local_20 == local_24) {
    if (local_24 + -1 == local_1c) {
      CharString(&local_2c);
      pCVar1 = &local_2c;
                    /* try { // try from 0809a549 to 0809a54d has its CatchHandler @ 0809a550 */
      std::vector<CharString,_std::allocator<CharString>_>::push_back(tokenVector,pCVar1);
      ~CharString(&local_2c,(int)pCVar1);
      local_18 = local_18 + 1;
    }
  }
  else {
    mid(&local_30,str,local_20,local_24 - local_20);
    pCVar1 = &local_30;
                    /* try { // try from 0809a4f3 to 0809a4f7 has its CatchHandler @ 0809a4fa */
    std::vector<CharString,_std::allocator<CharString>_>::push_back(tokenVector,pCVar1);
    ~CharString(&local_30,(int)pCVar1);
    local_18 = local_18 + 1;
  }
  return local_18;
}

// Address: 0x809a588
// Name: CharString::join
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1155
// Evidence: ev_ac0997e02e1d7240494c79ee3130b453c5beb58a1095483e7c398f9aa9f3decb
CharString *
CharString::join(CharString *__return_storage_ptr__,
                vector<CharString,_std::allocator<CharString>_> *tokenVector,
                CharString *separatorStr)

{
  bool bVar1;
  size_t sVar2;
  int32 iVar3;
  size_t __n;
  char *__src;
  undefined1 local_50 [8];
  undefined1 local_48 [8];
  __normal_iterator<const_CharString*,_std::vector<CharString,_std::allocator<CharString>_>_>
  local_40;
  vector<CharString,_std::allocator<CharString>_> local_3c;
  size_t local_30;
  int local_2c;
  CharStringData *local_28;
  char *local_24;
  byte local_1d;
  CharString *local_1c;
  byte local_15;
  CharString *local_14;
  size_t local_10;
  
                    /* Unresolved local var: char * separatorStrSrc@[???]
                       Unresolved local var: int32 separatorStrLen@[???]
                       Unresolved local var: int32 totalLength@[???]
                       Unresolved local var: CharStringData * newData@[???]
                       Unresolved local var: char * newDataBuf@[???] */
  bVar1 = std::vector<CharString,_std::allocator<CharString>_>::empty(tokenVector);
  if (bVar1) {
    CharString(__return_storage_ptr__);
  }
  else {
    local_3c.super__Vector_base<CharString,_std::allocator<CharString>_>._M_impl._M_end_of_storage =
         (CharString *)c_str(separatorStr);
    local_30 = length(separatorStr);
    sVar2 = std::vector<CharString,_std::allocator<CharString>_>::size(tokenVector);
    local_2c = (sVar2 - 1) * local_30;
                    /* Unresolved local var: bool token_runOnce@[???] */
    local_1d = 0;
                    /* Unresolved local var:
                       __normal_iterator<const_CharString*,_std::vector<CharString,_std::allocator<CharString>_>_>
                       token_iterator@[???]
                       Unresolved local var:
                       __normal_iterator<const_CharString*,_std::vector<CharString,_std::allocator<CharString>_>_>
                       token_iteratorEnd@[???] */
    std::vector<CharString,_std::allocator<CharString>_>::begin
              ((vector<CharString,_std::allocator<CharString>_> *)(local_48 + 4));
    std::vector<CharString,_std::allocator<CharString>_>::end
              ((vector<CharString,_std::allocator<CharString>_> *)local_48);
    while( true ) {
      bVar1 = __gnu_cxx::
              operator!=<const_CharString*,_std::vector<CharString,_std::allocator<CharString>_>_>
                        ((__normal_iterator<const_CharString*,_std::vector<CharString,_std::allocator<CharString>_>_>
                          *)(local_48 + 4),
                         (__normal_iterator<const_CharString*,_std::vector<CharString,_std::allocator<CharString>_>_>
                          *)local_48);
      if ((bVar1) && (local_1d = local_1d ^ 1, local_1d != 0)) {
        bVar1 = true;
      }
      else {
        bVar1 = false;
      }
      if (!bVar1) break;
                    /* Unresolved local var: CharString * token@[???] */
      local_1c = __gnu_cxx::
                 __normal_iterator<const_CharString*,_std::vector<CharString,_std::allocator<CharString>_>_>
                 ::operator*((__normal_iterator<const_CharString*,_std::vector<CharString,_std::allocator<CharString>_>_>
                              *)(local_48 + 4));
      while (local_1d != 0) {
        iVar3 = length(local_1c);
        local_2c = local_2c + iVar3;
        local_1d = 0;
      }
      __gnu_cxx::
      __normal_iterator<const_CharString*,_std::vector<CharString,_std::allocator<CharString>_>_>::
      operator++(&local_40,(int)(local_48 + 4));
    }
    if (local_2c == 0) {
      CharString(__return_storage_ptr__);
    }
    else {
      local_28 = CharStringData::createTerminated(local_2c);
      local_24 = CharStringData::getBuffer(local_28);
                    /* Unresolved local var: bool token_runOnce@[???] */
      local_15 = 0;
                    /* Unresolved local var:
                       __normal_iterator<const_CharString*,_std::vector<CharString,_std::allocator<CharString>_>_>
                       token_iterator@[???]
                       Unresolved local var:
                       __normal_iterator<const_CharString*,_std::vector<CharString,_std::allocator<CharString>_>_>
                       token_iteratorEnd@[???] */
      std::vector<CharString,_std::allocator<CharString>_>::begin
                ((vector<CharString,_std::allocator<CharString>_> *)(local_50 + 4));
      std::vector<CharString,_std::allocator<CharString>_>::end
                ((vector<CharString,_std::allocator<CharString>_> *)local_50);
      while( true ) {
        bVar1 = __gnu_cxx::
                operator!=<const_CharString*,_std::vector<CharString,_std::allocator<CharString>_>_>
                          ((__normal_iterator<const_CharString*,_std::vector<CharString,_std::allocator<CharString>_>_>
                            *)(local_50 + 4),
                           (__normal_iterator<const_CharString*,_std::vector<CharString,_std::allocator<CharString>_>_>
                            *)local_50);
        if ((bVar1) && (local_15 = local_15 ^ 1, local_15 != 0)) {
          bVar1 = true;
        }
        else {
          bVar1 = false;
        }
        if (!bVar1) break;
                    /* Unresolved local var: CharString * token@[???] */
        local_14 = __gnu_cxx::
                   __normal_iterator<const_CharString*,_std::vector<CharString,_std::allocator<CharString>_>_>
                   ::operator*((__normal_iterator<const_CharString*,_std::vector<CharString,_std::allocator<CharString>_>_>
                                *)(local_50 + 4));
        while (local_15 != 0) {
                    /* Unresolved local var: int32 tokenLength@[???] */
          if ((int)local_30 < 1) {
LAB_0809a74a:
            bVar1 = false;
          }
          else {
            std::vector<CharString,_std::allocator<CharString>_>::begin(&local_3c);
            bVar1 = __gnu_cxx::
                    operator!=<const_CharString*,_std::vector<CharString,_std::allocator<CharString>_>_>
                              ((__normal_iterator<const_CharString*,_std::vector<CharString,_std::allocator<CharString>_>_>
                                *)(local_50 + 4),
                               (__normal_iterator<const_CharString*,_std::vector<CharString,_std::allocator<CharString>_>_>
                                *)&local_3c);
            if (!bVar1) goto LAB_0809a74a;
            bVar1 = true;
          }
          if (bVar1) {
            memcpy(local_24,local_3c.super__Vector_base<CharString,_std::allocator<CharString>_>.
                            _M_impl._M_end_of_storage,local_30);
            local_24 = local_24 + local_30;
          }
          __n = length(local_14);
          local_10 = __n;
          __src = c_str(local_14);
          memcpy(local_24,__src,__n);
          local_24 = local_24 + local_10;
          local_15 = 0;
        }
        __gnu_cxx::
        __normal_iterator<const_CharString*,_std::vector<CharString,_std::allocator<CharString>_>_>
        ::operator++((__normal_iterator<const_CharString*,_std::vector<CharString,_std::allocator<CharString>_>_>
                      *)&local_3c.super__Vector_base<CharString,_std::allocator<CharString>_>.
                         _M_impl._M_finish,(int)(local_50 + 4));
      }
      CharString(__return_storage_ptr__,local_28);
    }
  }
  return __return_storage_ptr__;
}

// Address: 0x809a828
// Name: CharString::compare
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1192
// Evidence: ev_4761184de9144e46fda20d76b7a7b0c8fbd6b2db87572287976db61ac86b829f
int32 CharString::compare(CharString *src1,char *src2)

{
  char *__s1;
  int iVar1;
  
  __s1 = c_str(src1);
  iVar1 = strcmp(__s1,src2);
  return iVar1;
}

// Address: 0x809a84a
// Name: CharString::compare
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1197
// Evidence: ev_83569521faf212576190578068ea49610e7e3163afa4e9be8b6cdbb3c4efce21
int32 CharString::compare(CharString *src1,CharString *src2)

{
  char *__s2;
  char *__s1;
  int iVar1;
  
  __s2 = c_str(src2);
  __s1 = c_str(src1);
  iVar1 = strcmp(__s1,__s2);
  return iVar1;
}

// Address: 0x809a87c
// Name: CharString::compare
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1202
// Evidence: ev_0796ab7fd6f30a996f552a136bab905615223ca6097d954c9b6ea970468cca56
int32 CharString::compare(char *src1,CharString *src2)

{
  char *__s2;
  int iVar1;
  
  __s2 = c_str(src2);
  iVar1 = strcmp(src1,__s2);
  return iVar1;
}

// Address: 0x809a89e
// Name: CharString::compareNoCase
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1207
// Evidence: ev_a8a0ac2f73686eeedf5739bd3c63313b676c4cdde815109990c4c2e51771cb58
int32 CharString::compareNoCase(CharString *src1,char *src2)

{
  char *__s1;
  int iVar1;
  
  __s1 = c_str(src1);
  iVar1 = strcasecmp(__s1,src2);
  return iVar1;
}

// Address: 0x809a8c0
// Name: CharString::compareNoCase
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1212
// Evidence: ev_401aea288c5d19b0aa77d16265c5bc7674a7ab005a35101dabbc76657361e0e2
int32 CharString::compareNoCase(CharString *src1,CharString *src2)

{
  char *__s2;
  char *__s1;
  int iVar1;
  
  __s2 = c_str(src2);
  __s1 = c_str(src1);
  iVar1 = strcasecmp(__s1,__s2);
  return iVar1;
}

// Address: 0x809a8f2
// Name: CharString::compareNoCase
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1217
// Evidence: ev_e1f82ee321f60783e095402cc5387c3d4fae2f2514435b27210bcbe9bca3d3fa
int32 CharString::compareNoCase(char *src1,CharString *src2)

{
  char *__s2;
  int iVar1;
  
  __s2 = c_str(src2);
  iVar1 = strcasecmp(src1,__s2);
  return iVar1;
}

// Address: 0x809a914
// Name: operator+
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1222
// Evidence: ev_3b7b1351e02b58f54abde8d3f509ccf3c46925c3b82df2ffb86afb7ea9bb7297
CharString * operator+(CharString *__return_storage_ptr__,CharString *src1,char *src2)

{
  CharString::concat(__return_storage_ptr__,src1,src2);
  return __return_storage_ptr__;
}

// Address: 0x809a944
// Name: operator+
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1227
// Evidence: ev_48516c450e51bfd6f5490cd34bd333f788ac12c13e0a394e0d6d64f186b986fb
CharString * operator+(CharString *__return_storage_ptr__,CharString *src1,CharString *src2)

{
  CharString::concat(__return_storage_ptr__,src1,src2);
  return __return_storage_ptr__;
}

// Address: 0x809a974
// Name: operator+
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1232
// Evidence: ev_aa2b87cf77e1ecf214f47080774ca9c67ffe4b1ec6c7125673cada62d6fcc3b0
CharString * operator+(CharString *__return_storage_ptr__,CharString *src1,char src2)

{
  CharString::concat(__return_storage_ptr__,src1,src2);
  return __return_storage_ptr__;
}

// Address: 0x809a9ab
// Name: operator+
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1237
// Evidence: ev_2dcf9c585fe057b18df5ee20b4da56fd3abd7387cabb014af47ff6aba80acf1a
CharString * operator+(CharString *__return_storage_ptr__,char *src1,CharString *src2)

{
  CharString::concat(__return_storage_ptr__,src1,src2);
  return __return_storage_ptr__;
}

// Address: 0x809a9db
// Name: operator+
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1242
// Evidence: ev_8b45b802675b7164ae923a3429723be18b77e8722235f9a0540f53211fc9ea72
CharString * operator+(CharString *__return_storage_ptr__,char src1,CharString *src2)

{
  CharString::concat(__return_storage_ptr__,src1,src2);
  return __return_storage_ptr__;
}

// Address: 0x809aa12
// Name: operator==
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1247
// Evidence: ev_10785c0bfad035cc70ea9b06e40fa1f90536b0a7aaa315eb0d0ff0dd45593bcb
bool operator==(CharString *src1,char *src2)

{
  char cVar1;
  int32 iVar2;
  bool bVar3;
  
  cVar1 = CharString::operator[](src1,0);
  if (cVar1 == *src2) {
    iVar2 = CharString::compare(src1,src2);
    bVar3 = iVar2 == 0;
  }
  else {
    bVar3 = false;
  }
  return bVar3;
}

// Address: 0x809aa5a
// Name: operator==
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1254
// Evidence: ev_aa750e7e086ef56b3f218bf2fb72e8a6f9cb21952d1b9d63ed64e3050b873e65
bool operator==(CharString *src1,CharString *src2)

{
  char cVar1;
  char cVar2;
  int32 iVar3;
  int32 iVar4;
  bool bVar5;
  
  iVar3 = CharString::length(src1);
  iVar4 = CharString::length(src2);
  if (iVar3 == iVar4) {
    cVar1 = CharString::operator[](src1,0);
    cVar2 = CharString::operator[](src2,0);
    if (cVar1 == cVar2) {
      iVar3 = CharString::compare(src1,src2);
      bVar5 = iVar3 == 0;
    }
    else {
      bVar5 = false;
    }
  }
  else {
    bVar5 = false;
  }
  return bVar5;
}

// Address: 0x809aade
// Name: operator==
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1262
// Evidence: ev_4c9a05c91a6d8ce2d8226f9d2a207c8d4faa284438b8caf0a8035f77d5675171
bool operator==(char *src1,CharString *src2)

{
  char cVar1;
  char cVar2;
  int32 iVar3;
  bool bVar4;
  
  cVar1 = *src1;
  cVar2 = CharString::operator[](src2,0);
  if (cVar1 == cVar2) {
    iVar3 = CharString::compare(src1,src2);
    bVar4 = iVar3 == 0;
  }
  else {
    bVar4 = false;
  }
  return bVar4;
}

// Address: 0x809ab2b
// Name: operator!=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1269
// Evidence: ev_4669611449cb024abfa9b26d2d5e8374b048fb7aa2c744eb8f8c6b343e866393
bool operator!=(CharString *src1,char *src2)

{
  int32 iVar1;
  
  iVar1 = CharString::compare(src1,src2);
  return iVar1 != 0;
}

// Address: 0x809ab4a
// Name: operator!=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1274
// Evidence: ev_6172e36c903811f4b7ebc5b435d55ec2c690fb2d92933c8899699ba94d67a75f
bool operator!=(CharString *src1,CharString *src2)

{
  int32 iVar1;
  
  iVar1 = CharString::compare(src1,src2);
  return iVar1 != 0;
}

// Address: 0x809ab69
// Name: operator!=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1279
// Evidence: ev_b6a6b77f5a4e62573d0b7b774413ba9c86c7d523ffdbda8fe26ee59813391342
bool operator!=(char *src1,CharString *src2)

{
  int32 iVar1;
  
  iVar1 = CharString::compare(src1,src2);
  return iVar1 != 0;
}

// Address: 0x809ab88
// Name: operator<
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1284
// Evidence: ev_3227a62d1f2f95e415608297baab18510eb380ad6edc39039ac9f246b39ffec3
bool operator<(CharString *src1,char *src2)

{
  int32 iVar1;
  
  iVar1 = CharString::compare(src1,src2);
  return SUB41((uint)iVar1 >> 0x1f,0);
}

// Address: 0x809aba5
// Name: operator<
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1289
// Evidence: ev_6fab0b24784ea71072fb8d286b07086f892fbccc24265b0b147dcf45b6d567b3
bool operator<(CharString *src1,CharString *src2)

{
  int32 iVar1;
  
  iVar1 = CharString::compare(src1,src2);
  return SUB41((uint)iVar1 >> 0x1f,0);
}

// Address: 0x809abc2
// Name: operator<
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1294
// Evidence: ev_c05a9912a64bfdbb220b835a88776bfc5faf6e047687c0053ab520664149480d
bool operator<(char *src1,CharString *src2)

{
  int32 iVar1;
  
  iVar1 = CharString::compare(src1,src2);
  return SUB41((uint)iVar1 >> 0x1f,0);
}

// Address: 0x809abdf
// Name: operator<=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1299
// Evidence: ev_1311800c2ff689415c94925f57edc2aefee94180befb816640ab91306bebddf8
bool operator<=(CharString *src1,char *src2)

{
  int32 iVar1;
  
  iVar1 = CharString::compare(src1,src2);
  return iVar1 < 1;
}

// Address: 0x809abfe
// Name: operator<=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1304
// Evidence: ev_bdf736d05bfe16ae5fc02d1f4adcfcd6547f9c676e14c28ecc295f439f9009d8
bool operator<=(CharString *src1,CharString *src2)

{
  int32 iVar1;
  
  iVar1 = CharString::compare(src1,src2);
  return iVar1 < 1;
}

// Address: 0x809ac1d
// Name: operator<=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1309
// Evidence: ev_4413d038cdfe8abe58c21fa9591663141b308ca097bd2adc13454cf8e5a99c4f
bool operator<=(char *src1,CharString *src2)

{
  int32 iVar1;
  
  iVar1 = CharString::compare(src1,src2);
  return iVar1 < 1;
}

// Address: 0x809ac3c
// Name: operator>
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1314
// Evidence: ev_c4439f2941012b1d755b24ff9ae3572e486952cb31aef559de03ae4bd70451e2
bool operator>(CharString *src1,char *src2)

{
  int32 iVar1;
  
  iVar1 = CharString::compare(src1,src2);
  return 0 < iVar1;
}

// Address: 0x809ac5b
// Name: operator>
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1319
// Evidence: ev_0059e01e4cb178b5fd9cd3743f7bbd6a58871144cbb7c34a22b079a6249888b7
bool operator>(CharString *src1,CharString *src2)

{
  int32 iVar1;
  
  iVar1 = CharString::compare(src1,src2);
  return 0 < iVar1;
}

// Address: 0x809ac7a
// Name: operator>
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1324
// Evidence: ev_b13a96bc686323f5cc13db4ef478a63b29dc427949601ea9c1a0f596978be246
bool operator>(char *src1,CharString *src2)

{
  int32 iVar1;
  
  iVar1 = CharString::compare(src1,src2);
  return 0 < iVar1;
}

// Address: 0x809ac99
// Name: operator>=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1329
// Evidence: ev_d056734b2ee6d6bb32d80942a07ed7fbd3720c91f718e023a09360645b2d0cd7
bool operator>=(CharString *src1,char *src2)

{
  int32 iVar1;
  
  iVar1 = CharString::compare(src1,src2);
  return (bool)((byte)~(byte)((uint)iVar1 >> 0x18) >> 7);
}

// Address: 0x809acb8
// Name: operator>=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1334
// Evidence: ev_2750c24930238764e6e1b66dd63c319192fb3829013d93176549b5a943f7d660
bool operator>=(CharString *src1,CharString *src2)

{
  int32 iVar1;
  
  iVar1 = CharString::compare(src1,src2);
  return (bool)((byte)~(byte)((uint)iVar1 >> 0x18) >> 7);
}

// Address: 0x809acd7
// Name: operator>=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1339
// Evidence: ev_7580af9f431d1c95e1775bb0513a094cc380cc4e6f21e85b30d573becc9fff99
bool operator>=(char *src1,CharString *src2)

{
  int32 iVar1;
  
  iVar1 = CharString::compare(src1,src2);
  return (bool)((byte)~(byte)((uint)iVar1 >> 0x18) >> 7);
}

// Address: 0x809acf6
// Name: WideStringData::getLength
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1346
// Evidence: ev_652926ca4ff064f0649a5d794788af2bf2f81d183e0eee04b6a34320b8f54b24
/* DWARF original prototype: int32 getLength(WideStringData * this) */

int32 __thiscall WideStringData::getLength(WideStringData *this)

{
  return ((uint)(this->super_StringData).size_ >> 2) - 1;
}

// Address: 0x809ad08
// Name: WideStringData::getBuffer
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1351
// Evidence: ev_175cb276c3040d24448770a2212b49dba884a33812c74bcb7312b58ffed779ca
/* DWARF original prototype: wchar * getBuffer(WideStringData * this) */

wchar * __thiscall WideStringData::getBuffer(WideStringData *this)

{
  return (wchar *)(this + 1);
}

// Address: 0x809ad14
// Name: WideStringData::create
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1356
// Evidence: ev_08041977e35b2219262c4ad439999e13f79502222577c7abdaf9ff3fe7f44c27
WideStringData * WideStringData::create(int32 length)

{
  StringData *pSVar1;
  
                    /* Unresolved local var: int32 size@[???]
                       Unresolved local var: WideStringData * data@[???] */
  if (0 < length) {
    pSVar1 = StringData::create((length + 1) * 4);
    if (pSVar1 == (StringData *)0x0) {
      pSVar1 = (StringData *)0x0;
    }
    return (WideStringData *)pSVar1;
  }
                    /* WARNING: Subroutine does not return */
  __assert_fail("length > 0","../../Include/Core/Strings.cpp",0x54d,
                "static WideStringData* WideStringData::create(int32)");
}

// Address: 0x809ad70
// Name: WideStringData::createTerminated
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1369
// Evidence: ev_55c8b04042d10deaad0f81da22be475aeb2c2268aea6931f900382b65e97fb6e
WideStringData * WideStringData::createTerminated(int32 length)

{
  WideStringData *this;
  wchar *pwVar1;
  
                    /* Unresolved local var: WideStringData * data@[???] */
  this = create(length);
  pwVar1 = getBuffer(this);
  pwVar1[length] = 0;
  return this;
}

// Address: 0x809ada2
// Name: WideString::WideString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1380
// Evidence: ev_27d0d0c5fc67460b4d5179e0e322535ef325960e47bbb7b0022f14ce23b8a5cc
/* DWARF original prototype: void WideString(WideString * this) */

void __thiscall WideString::WideString(WideString *this)

{
  attachData(this,s_emptyWideStringData);
  return;
}

// Address: 0x809adbe
// Name: WideString::WideString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1385
// Evidence: ev_50de65bab97a59b7c005a34510e0e2a158e624c0d83275e1eba159b4220bdc67
/* DWARF original prototype: void WideString(WideString * this, WideString * src) */

void __thiscall WideString::WideString(WideString *this,WideString *src)

{
  WideStringData *newData;
  
                    /* Unresolved local var: WideStringData * srcData@[???] */
  newData = getData(src);
  attachData(this,newData);
  return;
}

// Address: 0x809ade6
// Name: WideString::WideString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1391
// Evidence: ev_e982157b53767f1107c13d6485d1b9c00e41702876cb69dae8868a609b630e9e
/* DWARF original prototype: void WideString(WideString * this, wchar * src) */

void __thiscall WideString::WideString(WideString *this,wchar *src)

{
  size_t length;
  WideStringData *this_00;
  wchar *__dest;
  
                    /* Unresolved local var: int32 length@[???]
                       Unresolved local var: WideStringData * data@[???] */
  length = wcslen(src);
  if (length == 0) {
    attachData(this,s_emptyWideStringData);
  }
  else {
    this_00 = WideStringData::create(length);
    __dest = WideStringData::getBuffer(this_00);
    memcpy(__dest,src,(length + 1) * 4);
    attachData(this,this_00);
  }
  return;
}

// Address: 0x809ae66
// Name: WideString::WideString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1407
// Evidence: ev_3dced62b5d2e71ec0aae01675dae0a34d286abb3af60eccaf6bf52c572e0cbae
/* DWARF original prototype: void WideString(WideString * this, wchar * src, int32 length) */

void __thiscall WideString::WideString(WideString *this,wchar *src,int32 length)

{
  WideStringData *this_00;
  wchar *__dest;
  
                    /* Unresolved local var: WideStringData * data@[???] */
  if (length == 0) {
    attachData(this,s_emptyWideStringData);
  }
  else {
    this_00 = WideStringData::createTerminated(length);
    __dest = WideStringData::getBuffer(this_00);
    memcpy(__dest,src,length * 4);
    attachData(this,this_00);
  }
  return;
}

// Address: 0x809aed8
// Name: WideString::WideString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1422
// Evidence: ev_c87f446b0026d0babc8fa4d53ba00afbd1f1bde2981794fc47e57767e0188166
/* DWARF original prototype: void WideString(WideString * this, wstring * src) */

void __thiscall WideString::WideString(WideString *this,wstring *src)

{
  int length;
  WideStringData *this_00;
  void *__src;
  wchar *__dest;
  
                    /* Unresolved local var: int32 length@[???]
                       Unresolved local var: WideStringData * data@[???] */
  length = std::wstring::size();
  if (length == 0) {
    attachData(this,s_emptyWideStringData);
  }
  else {
    this_00 = WideStringData::create(length);
    __src = (void *)std::wstring::c_str();
    __dest = WideStringData::getBuffer(this_00);
    memcpy(__dest,__src,(length + 1) * 4);
    attachData(this,this_00);
  }
  return;
}

// Address: 0x809af64
// Name: WideString::WideString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1438
// Evidence: ev_3a69582e90186b0d2e764326fa9db832d377b6031d0da8f825097e401e2bdc9c
/* DWARF original prototype: void WideString(WideString * this, wchar src) */

void __thiscall WideString::WideString(WideString *this,wchar src)

{
  WideStringData *this_00;
  wchar *pwVar1;
  
                    /* Unresolved local var: WideStringData * data@[???] */
  this_00 = WideStringData::createTerminated(1);
  pwVar1 = WideStringData::getBuffer(this_00);
  *pwVar1 = src;
  attachData(this,this_00);
  return;
}

// Address: 0x809af9e
// Name: WideString::WideString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1447
// Evidence: ev_626f76d3bcf097b6fc6964743085fc85ada1e7e5201cea516c9871e740ff3eaa
/* DWARF original prototype: void WideString(WideString * this, WideStringData * newData) */

void __thiscall WideString::WideString(WideString *this,WideStringData *newData)

{
  attachData(this,newData);
  return;
}

// Address: 0x809afb8
// Name: WideString::~WideString
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1452
// Evidence: ev_bd9e52a39dc6421f8f5fbdb3e2c401bcd125ffcd12d19ddff4b2f7fad4a7d09b
/* DWARF original prototype: void ~WideString(WideString * this, int __in_chrg) */

void __thiscall WideString::~WideString(WideString *this,int __in_chrg)

{
  StringData *this_00;
  
  this_00 = &getData(this)->super_StringData;
  StringData::decRef(this_00);
  return;
}

// Address: 0x809afd4
// Name: WideString::isWhiteSpace
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1458
// Evidence: ev_a9adbc362bd322c84c8fad896366265fe6c5beadce73128f45fe3540209da743
/* DWARF original prototype: bool isWhiteSpace(WideString * this) */

bool __thiscall WideString::isWhiteSpace(WideString *this)

{
  bool bVar1;
  wchar *local_10;
  
                    /* Unresolved local var: wchar * buf@[???] */
  local_10 = this->buffer_;
  while( true ) {
    if (*local_10 == 0) {
      return true;
    }
    bVar1 = isuspace(*local_10);
    if (!bVar1) break;
    local_10 = local_10 + 1;
  }
  return false;
}

// Address: 0x809b018
// Name: WideString::getHash
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1468
// Evidence: ev_4d5cfbc97acc08a5455fc832de4cf66d95d8dee1d9ec2f8ab2f2c1af6c090d70
/* DWARF original prototype: uint32 getHash(WideString * this) */

uint32 __thiscall WideString::getHash(WideString *this)

{
  int iVar1;
  bool bVar2;
  uint32 local_18;
  int *local_14;
  
                    /* Unresolved local var: uint32 value@[???]
                       Unresolved local var: wchar * str@[???] */
  bVar2 = isEmpty(this);
  if (bVar2) {
    local_18 = 0;
  }
  else {
    local_18 = 0;
    local_14 = this->buffer_;
    while( true ) {
                    /* Unresolved local var: wchar c@[???] */
      iVar1 = *local_14;
      local_14 = local_14 + 1;
      if (iVar1 == 0) break;
      local_18 = local_18 * 0x1003f + iVar1;
    }
    if (local_18 == 0) {
      local_18 = 1;
    }
  }
  return local_18;
}

// Address: 0x809b088
// Name: WideString::getAt
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1488
// Evidence: ev_d705d036ca01569a59ea73d441f5d490dff2a11cc906dbbc9b53c6c52dc380a0
/* DWARF original prototype: wchar getAt(WideString * this, int32 idx) */

wchar __thiscall WideString::getAt(WideString *this,int32 idx)

{
  int32 iVar1;
  
  if (-1 < idx) {
    iVar1 = length(this);
    if (idx <= iVar1) {
      return this->buffer_[idx];
    }
  }
                    /* WARNING: Subroutine does not return */
  __assert_fail("(idx >= 0) && (idx <= length())","../../Include/Core/Strings.cpp",0x5d1,
                "wchar WideString::getAt(int32) const");
}

// Address: 0x809b0da
// Name: WideString::setAt
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1494
// Evidence: ev_a646da4bb51abe656ff72e3ace3ebf94e5ee009546de36ee49a1dc4ca2ca07bf
/* DWARF original prototype: WideString setAt(WideString * this, int32 idx, wchar ch) */

WideString __thiscall WideString::setAt(WideString *this,int32 idx,wchar ch)

{
  int32 iVar1;
  WideStringData *this_00;
  WideStringData *this_01;
  wchar *pwVar2;
  wchar *__dest;
  int in_stack_00000010;
  
                    /* Unresolved local var: WideStringData * thisData@[???]
                       Unresolved local var: WideStringData * newData@[???] */
  if (-1 < ch) {
    iVar1 = length((WideString *)idx);
    if (ch < iVar1) {
      if (in_stack_00000010 == 0) {
                    /* WARNING: Subroutine does not return */
        __assert_fail("ch != 0","../../Include/Core/Strings.cpp",0x5d8,
                      "WideString WideString::setAt(int32, wchar)");
      }
      if (*(int *)(*(int *)idx + ch * 4) == in_stack_00000010) {
        WideString(this,(WideString *)idx);
      }
      else {
        this_00 = getData((WideString *)idx);
        iVar1 = WideStringData::getLength(this_00);
        this_01 = WideStringData::create(iVar1);
        iVar1 = WideStringData::getLength(this_00);
        pwVar2 = WideStringData::getBuffer(this_00);
        __dest = WideStringData::getBuffer(this_01);
        memcpy(__dest,pwVar2,(iVar1 + 1) * 4);
        pwVar2 = WideStringData::getBuffer(this_01);
        pwVar2[ch] = in_stack_00000010;
        WideString(this,this_01);
      }
      return (WideString)(wchar *)this;
    }
  }
                    /* WARNING: Subroutine does not return */
  __assert_fail("(idx >= 0) && (idx < length())","../../Include/Core/Strings.cpp",0x5d7,
                "WideString WideString::setAt(int32, wchar)");
}

// Address: 0x809b20c
// Name: WideString::startsWith
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1511
// Evidence: ev_65f56ce1306a352d6a8c46ad1ff175bd75224dca9d391c33c1c23490b9247bd9
/* DWARF original prototype: bool startsWith(WideString * this, wchar * pat, bool isIgnoreCase) */

bool __thiscall WideString::startsWith(WideString *this,wchar *pat,bool isIgnoreCase)

{
  size_t __n;
  int32 iVar1;
  wchar_t *pwVar2;
  int iVar3;
  bool bVar4;
  
                    /* Unresolved local var: int32 patLength@[???] */
  __n = wcslen(pat);
  iVar1 = length(this);
  if (iVar1 < (int)__n) {
    bVar4 = false;
  }
  else if (isIgnoreCase) {
    pwVar2 = c_str(this);
    iVar3 = wcsncasecmp(pwVar2,pat,__n);
    bVar4 = iVar3 == 0;
  }
  else {
    pwVar2 = c_str(this);
    iVar3 = wcsncmp(pwVar2,pat,__n);
    bVar4 = iVar3 == 0;
  }
  return bVar4;
}

// Address: 0x809b29e
// Name: WideString::endsWith
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1523
// Evidence: ev_905b5615a4f1928431e7dfe4e78eb5c8e0ab8891ab01b0414639d02079933f73
/* DWARF original prototype: bool endsWith(WideString * this, wchar * pat, bool isIgnoreCase) */

bool __thiscall WideString::endsWith(WideString *this,wchar *pat,bool isIgnoreCase)

{
  size_t __n;
  int32 iVar1;
  wchar *pwVar2;
  int iVar3;
  bool bVar4;
  
                    /* Unresolved local var: int32 patLength@[???] */
  __n = wcslen(pat);
  iVar1 = length(this);
  if (iVar1 < (int)__n) {
    bVar4 = false;
  }
  else if (isIgnoreCase) {
    pwVar2 = c_str(this);
    iVar1 = length(this);
    iVar3 = wcsncasecmp(pwVar2 + (iVar1 - __n),pat,__n);
    bVar4 = iVar3 == 0;
  }
  else {
    pwVar2 = c_str(this);
    iVar1 = length(this);
    iVar3 = wcsncmp(pwVar2 + (iVar1 - __n),pat,__n);
    bVar4 = iVar3 == 0;
  }
  return bVar4;
}

// Address: 0x809b370
// Name: WideString::front
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1535
// Evidence: ev_57fbe391f17c6268a3c1247af3aca9625c50faf557e09d90c5b99a96d73e6086
/* DWARF original prototype: wchar front(WideString * this) */

wchar __thiscall WideString::front(WideString *this)

{
  return *this->buffer_;
}

// Address: 0x809b37c
// Name: WideString::back
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1540
// Evidence: ev_1a6616e16bf34a1ea82d65ca811c3909705027b438b0fefa24c89a1f480df4f5
/* DWARF original prototype: wchar back(WideString * this) */

wchar __thiscall WideString::back(WideString *this)

{
  wchar *pwVar1;
  int32 iVar2;
  wchar wVar3;
  
  iVar2 = length(this);
  if (iVar2 == 0) {
    wVar3 = 0;
  }
  else {
    pwVar1 = this->buffer_;
    iVar2 = length(this);
    wVar3 = pwVar1[iVar2 + -1];
  }
  return wVar3;
}

// Address: 0x809b3ba
// Name: WideString::begin
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1545
// Evidence: ev_77409c039def9950c8f38a4608e4978f8f3ef0187589d19b1ace4336fa3a3990
/* DWARF original prototype: const_iterator begin(WideString * this) */

const_iterator __thiscall WideString::begin(WideString *this)

{
  return this->buffer_;
}

// Address: 0x809b3c4
// Name: WideString::end
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1550
// Evidence: ev_11b1cd455fa723c13fe9a38177617b34c608c91ad99424aefeec0d5b2dd1b8ac
/* DWARF original prototype: const_iterator end(WideString * this) */

const_iterator __thiscall WideString::end(WideString *this)

{
  wchar *pwVar1;
  int32 iVar2;
  
  pwVar1 = this->buffer_;
  iVar2 = length(this);
  return pwVar1 + iVar2;
}

// Address: 0x809b3e8
// Name: WideString::assign
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1555
// Evidence: ev_25f2b7546a0e04c0fb600d3d09b68fdac7cdb7b32b21031620854668900376c3
/* DWARF original prototype: void assign(WideString * this, wchar * src) */

void __thiscall WideString::assign(WideString *this,wchar *src)

{
  size_t srcLength;
  
  srcLength = wcslen(src);
  assign(this,src,srcLength);
  return;
}

// Address: 0x809b412
// Name: WideString::assign
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1560
// Evidence: ev_c1b7f1921c4d51949702faeb6602e41e05f21d796a1d2030b0467426c925d504
/* DWARF original prototype: void assign(WideString * this, wchar * src, int32 srcLength) */

void __thiscall WideString::assign(WideString *this,wchar *src,int32 srcLength)

{
  WideStringData *this_00;
  wchar *__dest;
  
                    /* Unresolved local var: WideStringData * newData@[???] */
  if (srcLength == 0) {
    clear(this);
  }
  else {
    this_00 = WideStringData::createTerminated(srcLength);
    __dest = WideStringData::getBuffer(this_00);
    memcpy(__dest,src,srcLength * 4);
    replaceData(this,this_00);
  }
  return;
}

// Address: 0x809b47a
// Name: WideString::assign
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1577
// Evidence: ev_184338ec652e10e01be7d0c5145be21838f7caa57c2498db2d9f34ae79c66e98
/* DWARF original prototype: void assign(WideString * this, WideString * src) */

void __thiscall WideString::assign(WideString *this,WideString *src)

{
  WideStringData *pWVar1;
  WideStringData *pWVar2;
  
  pWVar1 = getData(this);
  pWVar2 = getData(src);
  if (pWVar1 != pWVar2) {
    pWVar1 = getData(src);
    replaceData(this,pWVar1);
  }
  return;
}

// Address: 0x809b4c6
// Name: WideString::assign
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1584
// Evidence: ev_b00cdf95503e38181bcfc728d35cf54d1d56aa02060343ff72264ba8e1f1efde
/* DWARF original prototype: void assign(WideString * this, wchar src) */

void __thiscall WideString::assign(WideString *this,wchar src)

{
  WideStringData *this_00;
  wchar *pwVar1;
  
                    /* Unresolved local var: WideStringData * newData@[???] */
  if (src == 0) {
    clear(this);
  }
  else {
    this_00 = WideStringData::createTerminated(1);
    pwVar1 = WideStringData::getBuffer(this_00);
    *pwVar1 = src;
    replaceData(this,this_00);
  }
  return;
}

// Address: 0x809b512
// Name: WideString::clear
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1601
// Evidence: ev_f5027af1f9ebc916bebfc73c4d8ab3e40139abb1afee4177d676a589faf99aef
/* DWARF original prototype: void clear(WideString * this) */

void __thiscall WideString::clear(WideString *this)

{
  bool bVar1;
  
  bVar1 = isEmpty(this);
  if (!bVar1) {
    replaceData(this,s_emptyWideStringData);
  }
  return;
}

// Address: 0x809b540
// Name: WideString::operator[]
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1609
// Evidence: ev_a69b0cd13da8e42ee86e50f47a2e9f8fb86ff2aa397063f4a6e767e953b80566
/* DWARF original prototype: wchar operator[](WideString * this, int idx) */

wchar __thiscall WideString::operator[](WideString *this,int idx)

{
  wchar wVar1;
  
  wVar1 = getAt(this,idx);
  return wVar1;
}

// Address: 0x809b55a
// Name: WideString::operator_const_wchar*
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1614
// Evidence: ev_2fad06e389c1ff658a026f8cc4ee09cd4d495dec2028825e311de07c1192bd7a
/* DWARF original name: operator const wchar*
   DWARF original prototype: wchar * operator_const_wchar*(WideString * this) */

wchar * __thiscall WideString::operator_const_wchar_(WideString *this)

{
  return this->buffer_;
}

// Address: 0x809b564
// Name: WideString::operator=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1619
// Evidence: ev_3881d5b36eb882ac417f8bdd7afa043b3039903296e7ddff76e22d55ec0250f9
/* DWARF original prototype: WideString * operator=(WideString * this, wchar * src) */

WideString * __thiscall WideString::operator=(WideString *this,wchar *src)

{
  assign(this,src);
  return this;
}

// Address: 0x809b582
// Name: WideString::operator=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1625
// Evidence: ev_5a6d99c20c168ffbd38353ac839319f23098f2059c1e55275afb70be82abf610
/* DWARF original prototype: WideString * operator=(WideString * this, WideString * src) */

WideString * __thiscall WideString::operator=(WideString *this,WideString *src)

{
  assign(this,src);
  return this;
}

// Address: 0x809b5a0
// Name: WideString::operator=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1631
// Evidence: ev_aaf5bcedfcb6fbd84f9261a6866332e7d2d0bd6090f05e0da58fb946071f8d84
/* DWARF original prototype: WideString * operator=(WideString * this, wstring * src) */

WideString * __thiscall WideString::operator=(WideString *this,wstring *src)

{
  int32 srcLength;
  wchar *src_00;
  
  srcLength = std::wstring::size();
  src_00 = (wchar *)std::wstring::c_str();
  assign(this,src_00,srcLength);
  return this;
}

// Address: 0x809b5dc
// Name: WideString::operator=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1637
// Evidence: ev_a0b54c6a0bfed9c0135948de138fad4848057a8305935a16bdbdd012dbcc9c28
/* DWARF original prototype: WideString * operator=(WideString * this, wchar src) */

WideString * __thiscall WideString::operator=(WideString *this,wchar src)

{
  assign(this,src);
  return this;
}

// Address: 0x809b5fa
// Name: WideString::attachData
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1643
// Evidence: ev_fc1a554dd81bb6a5d7a4ea07181b8c02f80eac7a45a99cc9d638e28755a19d12
/* DWARF original prototype: void attachData(WideString * this, WideStringData * newData) */

void __thiscall WideString::attachData(WideString *this,WideStringData *newData)

{
  wchar *pwVar1;
  
  StringData::incRef(&newData->super_StringData);
  pwVar1 = WideStringData::getBuffer(newData);
  this->buffer_ = pwVar1;
  return;
}

// Address: 0x809b61e
// Name: WideString::replaceData
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1649
// Evidence: ev_0c058dd3319dc8da5c27c772b8220f853a4d2ad2bc9c8dd3d2591c83252ea118
/* DWARF original prototype: void replaceData(WideString * this, WideStringData * newData) */

void __thiscall WideString::replaceData(WideString *this,WideStringData *newData)

{
  StringData *this_00;
  wchar *pwVar1;
  
                    /* Unresolved local var: WideStringData * oldData@[???] */
  this_00 = &getData(this)->super_StringData;
  StringData::incRef(&newData->super_StringData);
  pwVar1 = WideStringData::getBuffer(newData);
  this->buffer_ = pwVar1;
  StringData::decRef(this_00);
  return;
}

// Address: 0x809b65a
// Name: WideString::getData
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1657
// Evidence: ev_624b1e3ad29b0a98528510cba7a739f907ff253cfded367e36d161036f3c425b
/* DWARF original prototype: WideStringData * getData(WideString * this) */

WideStringData * __thiscall WideString::getData(WideString *this)

{
  return (WideStringData *)(this->buffer_ + -2);
}

// Address: 0x809b668
// Name: WideString::find
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1662
// Evidence: ev_30b7f073ca99f41d76dc146142b9858b1b4dd2b7a2bb34a4b1cafebac32d94dc
/* DWARF original prototype: int32 find(WideString * this, wchar * pat) */

int32 __thiscall WideString::find(WideString *this,wchar *pat)

{
  size_t patLength;
  int32 iVar1;
  
  patLength = wcslen(pat);
  iVar1 = find(this,0,pat,patLength);
  return iVar1;
}

// Address: 0x809b69a
// Name: WideString::find
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1667
// Evidence: ev_fe7c71c9263ee20031ce8ead75ebf645d92f1637a54dbd45a5a34017fffd6330
/* DWARF original prototype: int32 find(WideString * this, int32 pos, wchar * pat) */

int32 __thiscall WideString::find(WideString *this,int32 pos,wchar *pat)

{
  size_t patLength;
  int32 iVar1;
  
  patLength = wcslen(pat);
  iVar1 = find(this,pos,pat,patLength);
  return iVar1;
}

// Address: 0x809b6ca
// Name: WideString::find
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1672
// Evidence: ev_3b6fcc1b48e95160179acc191b32326356840238e6526f600733f67a2b0a3248
/* DWARF original prototype: int32 find(WideString * this, wchar * pat, int32 patLength) */

int32 __thiscall WideString::find(WideString *this,wchar *pat,int32 patLength)

{
  int32 iVar1;
  
  iVar1 = find(this,0,pat,patLength);
  return iVar1;
}

// Address: 0x809b6f4
// Name: WideString::find
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1677
// Evidence: ev_cdc3751277013b0e1d1ff1aaf21a5e9027fc4ed2b71774551c684954bed8f9f4
/* DWARF original prototype: int32 find(WideString * this, int32 pos, wchar * pat, int32 patLength)
    */

int32 __thiscall WideString::find(WideString *this,int32 pos,wchar *pat,int32 patLength)

{
  bool bVar1;
  int32 iVar2;
  wchar *pwVar3;
  int iVar4;
  int32 local_10;
  
                    /* Unresolved local var: wchar * strBuf@[???]
                       Unresolved local var: int32 endPos@[???] */
  if (patLength != 0) {
    if ((pos < 0) || (iVar2 = length(this), iVar2 - pos < patLength)) {
      bVar1 = true;
    }
    else {
      bVar1 = false;
    }
    if (!bVar1) {
      pwVar3 = c_str(this);
      iVar2 = length(this);
                    /* Unresolved local var: int32 thisPos@[???] */
      for (local_10 = pos; local_10 <= iVar2 - patLength; local_10 = local_10 + 1) {
        iVar4 = memcmp(pwVar3 + local_10,pat,patLength * 4);
        if (iVar4 == 0) {
          return local_10;
        }
      }
    }
  }
  return -1;
}

// Address: 0x809b7a8
// Name: WideString::find
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1696
// Evidence: ev_b8933e39e015bf7f845129ef57d119bed01c7ab80f8a432ac98b77621390baee
/* DWARF original prototype: int32 find(WideString * this, WideString * pat) */

int32 __thiscall WideString::find(WideString *this,WideString *pat)

{
  int32 iVar1;
  wchar *pat_00;
  
  iVar1 = length(pat);
  pat_00 = c_str(pat);
  iVar1 = find(this,0,pat_00,iVar1);
  return iVar1;
}

// Address: 0x809b7e8
// Name: WideString::find
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1701
// Evidence: ev_0d7bafc2d7659150b44136e650f6d8a1ebe8637d8ef691c99172a5f7e06ceaba
/* DWARF original prototype: int32 find(WideString * this, int32 pos, WideString * pat) */

int32 __thiscall WideString::find(WideString *this,int32 pos,WideString *pat)

{
  int32 iVar1;
  wchar *pat_00;
  
  iVar1 = length(pat);
  pat_00 = c_str(pat);
  iVar1 = find(this,pos,pat_00,iVar1);
  return iVar1;
}

// Address: 0x809b828
// Name: WideString::find
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1706
// Evidence: ev_cd0f96e097a13703a67c1d098345ba65018843ef00e77da1bbf14be19a8c6291
/* DWARF original prototype: int32 find(WideString * this, wchar pat) */

int32 __thiscall WideString::find(WideString *this,wchar pat)

{
  int32 iVar1;
  
  iVar1 = find(this,0,pat);
  return iVar1;
}

// Address: 0x809b84a
// Name: WideString::find
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1711
// Evidence: ev_b5640ed34647b12fb5c8a66d008fde43604689c1bf7670b3819d05a98f9cef6d
/* DWARF original prototype: int32 find(WideString * this, int32 pos, wchar pat) */

int32 __thiscall WideString::find(WideString *this,int32 pos,wchar pat)

{
  bool bVar1;
  int32 iVar2;
  wchar *pwVar3;
  int32 local_10;
  
                    /* Unresolved local var: wchar * strBuf@[???]
                       Unresolved local var: int32 endPos@[???] */
  if (pat != 0) {
    if ((pos < 0) || (iVar2 = length(this), iVar2 <= pos)) {
      bVar1 = true;
    }
    else {
      bVar1 = false;
    }
    if (!bVar1) {
      pwVar3 = c_str(this);
      iVar2 = length(this);
                    /* Unresolved local var: int32 thisPos@[???] */
      for (local_10 = pos; local_10 <= iVar2 + -1; local_10 = local_10 + 1) {
        if (pwVar3[local_10] == pat) {
          return local_10;
        }
      }
    }
  }
  return -1;
}

// Address: 0x809b8de
// Name: WideString::rfind
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1731
// Evidence: ev_aeb6a26fdb1d6a7a4acac25dfe073a4ddf3d7a1f035d3aba8bcda93d7a919031
/* DWARF original prototype: int32 rfind(WideString * this, wchar * pat) */

int32 __thiscall WideString::rfind(WideString *this,wchar *pat)

{
  size_t patLength;
  int32 iVar1;
  
                    /* Unresolved local var: int32 patLength@[???] */
  patLength = wcslen(pat);
  iVar1 = length(this);
  iVar1 = rfind(this,iVar1 - patLength,pat,patLength);
  return iVar1;
}

// Address: 0x809b920
// Name: WideString::rfind
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1737
// Evidence: ev_d911aaf431cb0754a5843d9d882cdca0db306a839f8ee4a937e6d8191811bfe1
/* DWARF original prototype: int32 rfind(WideString * this, int32 pos, wchar * pat) */

int32 __thiscall WideString::rfind(WideString *this,int32 pos,wchar *pat)

{
  size_t patLength;
  int32 iVar1;
  
  patLength = wcslen(pat);
  iVar1 = rfind(this,pos,pat,patLength);
  return iVar1;
}

// Address: 0x809b950
// Name: WideString::rfind
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1742
// Evidence: ev_38501474c252b0ef12494911ffeeaa9343eaa5bfe14fad20138753d344e38baf
/* DWARF original prototype: int32 rfind(WideString * this, wchar * pat, int32 patLength) */

int32 __thiscall WideString::rfind(WideString *this,wchar *pat,int32 patLength)

{
  int32 iVar1;
  
  iVar1 = length(this);
  iVar1 = rfind(this,iVar1 - patLength,pat,patLength);
  return iVar1;
}

// Address: 0x809b984
// Name: WideString::rfind
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1747
// Evidence: ev_6e7952e5045144dff272f63f5e85e4f7f63b64d0b2d69edb0cc2d1349e33c231
/* DWARF original prototype: int32 rfind(WideString * this, int32 pos, wchar * pat, int32 patLength)
    */

int32 __thiscall WideString::rfind(WideString *this,int32 pos,wchar *pat,int32 patLength)

{
  bool bVar1;
  int32 iVar2;
  wchar *pwVar3;
  int iVar4;
  int32 local_10;
  
                    /* Unresolved local var: wchar * strBuf@[???] */
  if (patLength != 0) {
    if ((pos < 0) || (iVar2 = length(this), iVar2 - pos < patLength)) {
      bVar1 = true;
    }
    else {
      bVar1 = false;
    }
    if (!bVar1) {
      pwVar3 = c_str(this);
                    /* Unresolved local var: int32 thisPos@[???] */
      for (local_10 = pos; -1 < local_10; local_10 = local_10 + -1) {
        iVar4 = memcmp(pwVar3 + local_10,pat,patLength * 4);
        if (iVar4 == 0) {
          return local_10;
        }
      }
    }
  }
  return -1;
}

// Address: 0x809ba26
// Name: WideString::rfind
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1766
// Evidence: ev_a119f05264fc6f017c9e7e7eb7949edbfabfe89ceed20608c22b98d8e86988ab
/* DWARF original prototype: int32 rfind(WideString * this, WideString * pat) */

int32 __thiscall WideString::rfind(WideString *this,WideString *pat)

{
  int32 iVar1;
  wchar *pat_00;
  int32 iVar2;
  
                    /* Unresolved local var: int32 patLength@[???] */
  iVar1 = length(pat);
  pat_00 = c_str(pat);
  iVar2 = length(this);
  iVar1 = rfind(this,iVar2 - iVar1,pat_00,iVar1);
  return iVar1;
}

// Address: 0x809ba76
// Name: WideString::rfind
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1772
// Evidence: ev_6b0590429cdd5c9f7e451f933a03f8d9adf74d689e6151f0588f7fbf2ac9d931
/* DWARF original prototype: int32 rfind(WideString * this, int32 pos, WideString * pat) */

int32 __thiscall WideString::rfind(WideString *this,int32 pos,WideString *pat)

{
  int32 iVar1;
  wchar *pat_00;
  
  iVar1 = length(pat);
  pat_00 = c_str(pat);
  iVar1 = rfind(this,pos,pat_00,iVar1);
  return iVar1;
}

// Address: 0x809bab6
// Name: WideString::rfind
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1777
// Evidence: ev_efa09c8154e7ccd0146a906aca25b52f5f33ccda3f175db077f7ebffdc2a6e5c
/* DWARF original prototype: int32 rfind(WideString * this, wchar pat) */

int32 __thiscall WideString::rfind(WideString *this,wchar pat)

{
  int32 iVar1;
  
  iVar1 = length(this);
  iVar1 = rfind(this,iVar1 + -1,pat);
  return iVar1;
}

// Address: 0x809bae2
// Name: WideString::rfind
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1782
// Evidence: ev_6dd4dfa048ea5ef6bff872890cf3f54402492c61ae47d521fdb842ca9e2c00f3
/* DWARF original prototype: int32 rfind(WideString * this, int32 pos, wchar pat) */

int32 __thiscall WideString::rfind(WideString *this,int32 pos,wchar pat)

{
  bool bVar1;
  int32 iVar2;
  wchar *pwVar3;
  int32 local_10;
  
                    /* Unresolved local var: wchar * strBuf@[???] */
  if (pat != 0) {
    if ((pos < 0) || (iVar2 = length(this), iVar2 <= pos)) {
      bVar1 = true;
    }
    else {
      bVar1 = false;
    }
    if (!bVar1) {
      pwVar3 = c_str(this);
                    /* Unresolved local var: int32 thisPos@[???] */
      for (local_10 = pos; -1 < local_10; local_10 = local_10 + -1) {
        if (pwVar3[local_10] == pat) {
          return local_10;
        }
      }
    }
  }
  return -1;
}

// Address: 0x809bb64
// Name: insert
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1801
// Evidence: ev_727ac0377e0d118283c8d038234277a56ce870adc6bd366f634188eadc707b3e
WideString * insert(WideString *__return_storage_ptr__,WideString *str,int32 pos,wchar *src)

{
  size_t srcLength;
  
  srcLength = wcslen(src);
  insert(__return_storage_ptr__,str,pos,src,srcLength);
  return __return_storage_ptr__;
}

// Address: 0x809bbb0
// Name: insert
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1806
// Evidence: ev_ffc67ae986c03d452e4909d2cd8438e2242233dab67d9cf325e86b75b364a2da
WideString *
insert(WideString *__return_storage_ptr__,WideString *str,int32 pos,wchar *src,int32 srcLength)

{
  int32 iVar1;
  WideStringData *this;
  wchar *pwVar2;
  wchar *pwVar3;
  
                    /* Unresolved local var: WideStringData * newData@[???] */
  if (-1 < pos) {
    iVar1 = WideString::length(str);
    if (pos <= iVar1) {
      iVar1 = WideString::length(str);
      if (iVar1 == 0) {
        WideString::WideString(__return_storage_ptr__,src,srcLength);
      }
      else if (srcLength == 0) {
        WideString::WideString(__return_storage_ptr__,str);
      }
      else {
        iVar1 = WideString::length(str);
        this = WideStringData::createTerminated(iVar1 + srcLength);
        pwVar2 = WideString::c_str(str);
        pwVar3 = WideStringData::getBuffer(this);
        memcpy(pwVar3,pwVar2,pos * 4);
        pwVar2 = WideStringData::getBuffer(this);
        memcpy(pwVar2 + pos,src,srcLength * 4);
        iVar1 = WideString::length(str);
        pwVar2 = WideString::c_str(str);
        pwVar3 = WideStringData::getBuffer(this);
        memcpy(pwVar3 + pos + srcLength,pwVar2 + pos,(iVar1 - pos) * 4);
        WideString::WideString(__return_storage_ptr__,this);
      }
      return __return_storage_ptr__;
    }
  }
                    /* WARNING: Subroutine does not return */
  __assert_fail("0 <= pos && pos <= str.length()","../../Include/Core/Strings.cpp",0x70f,
                "WideString insert(const WideString&, int32, const wchar*, int32)");
}

// Address: 0x809bd30
// Name: insert
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1826
// Evidence: ev_79c94ab85243d4efa8fd37d52003d56edc937e5ff07af7b4c6a62f8120355ac4
WideString * insert(WideString *__return_storage_ptr__,WideString *str,int32 pos,WideString *src)

{
  int32 iVar1;
  wchar *src_00;
  
  iVar1 = WideString::length(str);
  if (iVar1 == 0) {
    WideString::WideString(__return_storage_ptr__,src);
  }
  else {
    iVar1 = WideString::length(src);
    if (iVar1 == 0) {
      WideString::WideString(__return_storage_ptr__,str);
    }
    else {
      iVar1 = WideString::length(src);
      src_00 = WideString::c_str(src);
      insert(__return_storage_ptr__,str,pos,src_00,iVar1);
    }
  }
  return __return_storage_ptr__;
}

// Address: 0x809bdd6
// Name: insert
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1837
// Evidence: ev_804dba6d0b20352eb6638e4b55cbeae624f75663f1ee28b74696d2d1642c07a2
WideString * insert(WideString *__return_storage_ptr__,WideString *str,int32 pos,wchar src)

{
  int32 iVar1;
  WideStringData *this;
  wchar *pwVar2;
  wchar *pwVar3;
  
                    /* Unresolved local var: WideStringData * newData@[???] */
  if (-1 < pos) {
    iVar1 = WideString::length(str);
    if (pos <= iVar1) {
      iVar1 = WideString::length(str);
      if (iVar1 == 0) {
        WideString::WideString(__return_storage_ptr__,src);
      }
      else if (src == 0) {
        WideString::WideString(__return_storage_ptr__,str);
      }
      else {
        iVar1 = WideString::length(str);
        this = WideStringData::createTerminated(iVar1 + 1);
        pwVar2 = WideString::c_str(str);
        pwVar3 = WideStringData::getBuffer(this);
        memcpy(pwVar3,pwVar2,pos * 4);
        pwVar2 = WideStringData::getBuffer(this);
        pwVar2[pos] = src;
        iVar1 = WideString::length(str);
        pwVar2 = WideString::c_str(str);
        pwVar3 = WideStringData::getBuffer(this);
        memcpy(pwVar3 + pos + 1,pwVar2 + pos,(iVar1 - pos) * 4);
        WideString::WideString(__return_storage_ptr__,this);
      }
      return __return_storage_ptr__;
    }
  }
                    /* WARNING: Subroutine does not return */
  __assert_fail("0 <= pos && pos <= str.length()","../../Include/Core/Strings.cpp",0x72e,
                "WideString insert(const WideString&, int32, wchar)");
}

// Address: 0x809bf34
// Name: remove
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1857
// Evidence: ev_e56b918ee86a5c7dd608afdc175e6f80da1d1469bf40fb843733f2ffaf4c8d8f
WideString * remove(WideString *__return_storage_ptr__,WideString *str,int32 pos,int32 removeLength)

{
  int32 iVar1;
  WideStringData *this;
  wchar *pwVar2;
  wchar *pwVar3;
  
                    /* Unresolved local var: WideStringData * newData@[???] */
  if (-1 < pos) {
    iVar1 = WideString::length(str);
    if (pos <= iVar1) {
      if (-1 < removeLength) {
        iVar1 = WideString::length(str);
        if (pos + removeLength <= iVar1) {
          if (removeLength == 0) {
            WideString::WideString(__return_storage_ptr__,str);
          }
          else {
            iVar1 = WideString::length(str);
            if (iVar1 == removeLength) {
              WideString::WideString(__return_storage_ptr__);
            }
            else {
              iVar1 = WideString::length(str);
              this = WideStringData::createTerminated(iVar1 - removeLength);
              pwVar2 = WideString::c_str(str);
              pwVar3 = WideStringData::getBuffer(this);
              memcpy(pwVar3,pwVar2,pos * 4);
              iVar1 = WideString::length(str);
              pwVar2 = WideString::c_str(str);
              pwVar3 = WideStringData::getBuffer(this);
              memcpy(pwVar3 + pos,pwVar2 + pos + removeLength,((iVar1 - pos) - removeLength) * 4);
              WideString::WideString(__return_storage_ptr__,this);
            }
          }
          return __return_storage_ptr__;
        }
      }
                    /* WARNING: Subroutine does not return */
      __assert_fail("0 <= removeLength && pos + removeLength <= str.length()",
                    "../../Include/Core/Strings.cpp",0x743,
                    "WideString remove(const WideString&, int32, int32)");
    }
  }
                    /* WARNING: Subroutine does not return */
  __assert_fail("0 <= pos && pos <= str.length()","../../Include/Core/Strings.cpp",0x742,
                "WideString remove(const WideString&, int32, int32)");
}

// Address: 0x809c0bb
// Name: replace
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1877
// Evidence: ev_ac0e767c4513cc7a5ee1c6452caa416dcc9cc87046f8604ffc65cb35315902e9
WideString * replace(WideString *__return_storage_ptr__,WideString *str,wchar pat,wchar target)

{
  int32 iVar1;
  WideStringData *this;
  wchar *pwVar2;
  wchar *pwVar3;
  int local_10;
  
                    /* Unresolved local var: WideStringData * newData@[???]
                       Unresolved local var: wchar * newBuffer@[???]
                       Unresolved local var: wchar * strBuffer@[???]
                       Unresolved local var: int32 strLength@[???] */
  if (pat == 0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("pat != 0","../../Include/Core/Strings.cpp",0x756,
                  "WideString replace(const WideString&, wchar, wchar)");
  }
  if (target == 0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("target != 0","../../Include/Core/Strings.cpp",0x757,
                  "WideString replace(const WideString&, wchar, wchar)");
  }
  iVar1 = WideString::length(str);
  if (iVar1 == 0) {
    WideString::WideString(__return_storage_ptr__);
  }
  else {
    iVar1 = WideString::length(str);
    this = WideStringData::createTerminated(iVar1);
    pwVar2 = WideStringData::getBuffer(this);
    pwVar3 = WideString::c_str(str);
    iVar1 = WideString::length(str);
                    /* Unresolved local var: int32 i@[???] */
    for (local_10 = 0; local_10 < iVar1; local_10 = local_10 + 1) {
      if (pwVar3[local_10] == pat) {
        pwVar2[local_10] = target;
      }
      else {
        pwVar2[local_10] = pwVar3[local_10];
      }
    }
    WideString::WideString(__return_storage_ptr__,this);
  }
  return __return_storage_ptr__;
}

// Address: 0x809c1e9
// Name: replace
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1902
// Evidence: ev_364433532c27a09f2b380e783d3d6a27461ff99cfbced3439743543b5bcf2258
WideString * replace(WideString *__return_storage_ptr__,WideString *str,wchar *pat,wchar *target)

{
  size_t targetLength;
  size_t patLength;
  
  targetLength = wcslen(target);
  patLength = wcslen(pat);
  replace(__return_storage_ptr__,str,pat,patLength,target,targetLength);
  return __return_storage_ptr__;
}

// Address: 0x809c248
// Name: replace
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1908
// Evidence: ev_7698f26aad8c63bfca3bce299f50344fea2da21136ed5dbd4c366e5b28694c98
WideString *
replace(WideString *__return_storage_ptr__,WideString *str,wchar *pat,int32 patLength,wchar *target,
       int32 targetLength)

{
  wchar *pwVar1;
  int32 iVar2;
  int iVar3;
  WideStringData *this;
  wchar *pwVar4;
  int local_30;
  int local_18;
  int local_14;
  int local_10;
  
                    /* Unresolved local var: wchar * strBuffer@[???]
                       Unresolved local var: int32 strLength@[???]
                       Unresolved local var: int32 replaceCount@[???]
                       Unresolved local var: int32 wordDelta@[???]
                       Unresolved local var: int32 nowLength@[???]
                       Unresolved local var: int32 newLength@[???]
                       Unresolved local var: WideStringData * newData@[???]
                       Unresolved local var: wchar * newBuffer@[???] */
  if (patLength == 0) {
    WideString::WideString(__return_storage_ptr__,str);
  }
  else {
    pwVar1 = WideString::c_str(str);
    iVar2 = WideString::length(str);
    local_30 = 0;
                    /* Unresolved local var: int32 i@[???] */
    local_18 = 0;
    while (local_18 <= iVar2 - patLength) {
      iVar3 = memcmp(pwVar1 + local_18,pat,patLength * 4);
      if (iVar3 == 0) {
        local_30 = local_30 + 1;
        local_18 = local_18 + patLength;
      }
      else {
        local_18 = local_18 + 1;
      }
    }
    if (local_30 == 0) {
      WideString::WideString(__return_storage_ptr__,str);
    }
    else {
      iVar3 = (targetLength - patLength) * local_30 + iVar2;
      if (iVar3 != 0) {
        this = WideStringData::createTerminated(iVar3);
        pwVar4 = WideStringData::getBuffer(this);
                    /* Unresolved local var: int32 i@[???]
                       Unresolved local var: int32 ni@[???] */
        local_14 = 0;
        local_10 = 0;
        while (local_14 < iVar2) {
          if ((iVar2 - patLength < local_14) ||
             (iVar3 = memcmp(pwVar1 + local_14,pat,patLength * 4), iVar3 != 0)) {
            pwVar4[local_10] = pwVar1[local_14];
            local_10 = local_10 + 1;
            local_14 = local_14 + 1;
          }
          else {
            memcpy(pwVar4 + local_10,target,targetLength * 4);
            local_14 = local_14 + patLength;
            local_10 = local_10 + targetLength;
          }
        }
        WideString::WideString(__return_storage_ptr__,this);
        return __return_storage_ptr__;
      }
      WideString::WideString(__return_storage_ptr__);
    }
  }
  return __return_storage_ptr__;
}

// Address: 0x809c427
// Name: replace
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1965
// Evidence: ev_9ef0ae0439f785d721aa4834b5624763829e6b6769c4c489aa66b61600c7a091
WideString *
replace(WideString *__return_storage_ptr__,WideString *str,WideString *pat,WideString *target)

{
  int32 targetLength;
  wchar *target_00;
  int32 patLength;
  wchar *pat_00;
  
  targetLength = WideString::length(target);
  target_00 = WideString::c_str(target);
  patLength = WideString::length(pat);
  pat_00 = WideString::c_str(pat);
  replace(__return_storage_ptr__,str,pat_00,patLength,target_00,targetLength);
  return __return_storage_ptr__;
}

// Address: 0x809c4a2
// Name: left
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1970
// Evidence: ev_3ca88e1dce0e1f33910b823ed28404625c013f65d0dfc78619b1c019b6e1f06e
WideString * left(WideString *__return_storage_ptr__,WideString *str,int32 length)

{
  int32 iVar1;
  wchar *src;
  
  if (length < 0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("0 <= length","../../Include/Core/Strings.cpp",0x7b3,
                  "WideString left(const WideString&, int32)");
  }
  iVar1 = WideString::length(str);
  if (length < iVar1) {
    src = WideString::c_str(str);
    WideString::WideString(__return_storage_ptr__,src,length);
  }
  else {
    WideString::WideString(__return_storage_ptr__,str);
  }
  return __return_storage_ptr__;
}

// Address: 0x809c52c
// Name: mid
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1979
// Evidence: ev_1c41bc1391df334cbf4a69e0a042754ded4da4a165334e1e0b21f1245770ec8b
WideString * mid(WideString *__return_storage_ptr__,WideString *str,int32 start)

{
  int32 iVar1;
  wchar *pwVar2;
  
  if (start < 0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("0 <= start","../../Include/Core/Strings.cpp",0x7bc,
                  "WideString mid(const WideString&, int32)");
  }
  if (start == 0) {
    WideString::WideString(__return_storage_ptr__,str);
  }
  else {
    iVar1 = WideString::length(str);
    if (start < iVar1) {
      iVar1 = WideString::length(str);
      pwVar2 = WideString::c_str(str);
      WideString::WideString(__return_storage_ptr__,pwVar2 + start,iVar1 - start);
    }
    else {
      WideString::WideString(__return_storage_ptr__);
    }
  }
  return __return_storage_ptr__;
}

// Address: 0x809c5df
// Name: mid
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:1991
// Evidence: ev_dcaae56ee4563d4adb0bc298824c57416f925b256df04fc0edd1656b98736d5f
WideString * mid(WideString *__return_storage_ptr__,WideString *str,int32 start,int32 length)

{
  int32 iVar1;
  wchar *pwVar2;
  
  if (start < 0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("0 <= start","../../Include/Core/Strings.cpp",0x7c8,
                  "WideString mid(const WideString&, int32, int32)");
  }
  if (length < 0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("0 <= length","../../Include/Core/Strings.cpp",0x7c9,
                  "WideString mid(const WideString&, int32, int32)");
  }
  iVar1 = WideString::length(str);
  if (start < iVar1) {
    iVar1 = WideString::length(str);
    if (iVar1 < start + length) {
      iVar1 = WideString::length(str);
      length = iVar1 - start;
    }
    pwVar2 = WideString::c_str(str);
    WideString::WideString(__return_storage_ptr__,pwVar2 + start,length);
  }
  else {
    WideString::WideString(__return_storage_ptr__);
  }
  return __return_storage_ptr__;
}

// Address: 0x809c6cb
// Name: right
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2005
// Evidence: ev_013ade107c3ffc28f9dbf88113bfd260f35669a6965b0dfd4572d6b698354a68
WideString * right(WideString *__return_storage_ptr__,WideString *str,int32 length)

{
  int32 iVar1;
  wchar *pwVar2;
  
  if (length < 0) {
                    /* WARNING: Subroutine does not return */
    __assert_fail("0 <= length","../../Include/Core/Strings.cpp",0x7d6,
                  "WideString right(const WideString&, int32)");
  }
  iVar1 = WideString::length(str);
  if (length < iVar1) {
    pwVar2 = WideString::c_str(str);
    iVar1 = WideString::length(str);
    WideString::WideString(__return_storage_ptr__,pwVar2 + (iVar1 - length),length);
  }
  else {
    WideString::WideString(__return_storage_ptr__,str);
  }
  return __return_storage_ptr__;
}

// Address: 0x809c775
// Name: lower
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2014
// Evidence: ev_f8b4368e0222f2224a43ffed379ed4ff68ca06d150e51b49b8d52eaa7abe147b
WideString * lower(WideString *__return_storage_ptr__,WideString *str)

{
  int32 iVar1;
  WideStringData *this;
  wchar *pwVar2;
  wchar *pwVar3;
  wint_t wVar4;
  int local_10;
  
                    /* Unresolved local var: WideStringData * newData@[???]
                       Unresolved local var: wchar * strBuf@[???]
                       Unresolved local var: wchar * newBuf@[???] */
  iVar1 = WideString::length(str);
  if (iVar1 == 0) {
    WideString::WideString(__return_storage_ptr__);
  }
  else {
    iVar1 = WideString::length(str);
    this = WideStringData::createTerminated(iVar1);
    pwVar2 = WideString::c_str(str);
    pwVar3 = WideStringData::getBuffer(this);
                    /* Unresolved local var: int32 i@[???] */
    local_10 = 0;
    while( true ) {
      iVar1 = WideString::length(str);
      if (iVar1 <= local_10) break;
      wVar4 = towlower(pwVar2[local_10]);
      pwVar3[local_10] = wVar4;
      local_10 = local_10 + 1;
    }
    WideString::WideString(__return_storage_ptr__,this);
  }
  return __return_storage_ptr__;
}

// Address: 0x809c835
// Name: upper
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2032
// Evidence: ev_3eb428449ad39586837776aee057b7c1f47c65314486556b251a83c788bed2df
WideString * upper(WideString *__return_storage_ptr__,WideString *str)

{
  int32 iVar1;
  WideStringData *this;
  wchar *pwVar2;
  wchar *pwVar3;
  wint_t wVar4;
  int local_10;
  
                    /* Unresolved local var: WideStringData * newData@[???]
                       Unresolved local var: wchar * strBuf@[???]
                       Unresolved local var: wchar * newBuf@[???] */
  iVar1 = WideString::length(str);
  if (iVar1 == 0) {
    WideString::WideString(__return_storage_ptr__);
  }
  else {
    iVar1 = WideString::length(str);
    this = WideStringData::createTerminated(iVar1);
    pwVar2 = WideString::c_str(str);
    pwVar3 = WideStringData::getBuffer(this);
                    /* Unresolved local var: int32 i@[???] */
    local_10 = 0;
    while( true ) {
      iVar1 = WideString::length(str);
      if (iVar1 <= local_10) break;
      wVar4 = towupper(pwVar2[local_10]);
      pwVar3[local_10] = wVar4;
      local_10 = local_10 + 1;
    }
    WideString::WideString(__return_storage_ptr__,this);
  }
  return __return_storage_ptr__;
}

// Address: 0x809c8f5
// Name: reverse
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2050
// Evidence: ev_0bee8692cd86caec7038bb2081dcb40ef5ce2b613c7ec5b83a4126632d7ea4b7
WideString * reverse(WideString *__return_storage_ptr__,WideString *str)

{
  int32 iVar1;
  WideStringData *this;
  wchar *pwVar2;
  wchar *pwVar3;
  int32 iVar4;
  int local_10;
  
                    /* Unresolved local var: WideStringData * newData@[???]
                       Unresolved local var: int32 strLength@[???]
                       Unresolved local var: wchar * strBuf@[???]
                       Unresolved local var: wchar * newBuf@[???] */
  iVar1 = WideString::length(str);
  if (iVar1 == 0) {
    WideString::WideString(__return_storage_ptr__);
  }
  else {
    iVar1 = WideString::length(str);
    this = WideStringData::createTerminated(iVar1);
    iVar1 = WideString::length(str);
    pwVar2 = WideString::c_str(str);
    pwVar3 = WideStringData::getBuffer(this);
                    /* Unresolved local var: int32 i@[???] */
    local_10 = 0;
    while( true ) {
      iVar4 = WideString::length(str);
      if (iVar4 <= local_10) break;
      pwVar3[local_10] = pwVar2[(iVar1 - local_10) + -1];
      local_10 = local_10 + 1;
    }
    WideString::WideString(__return_storage_ptr__,this);
  }
  return __return_storage_ptr__;
}

// Address: 0x809c9c5
// Name: trimLeft
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2069
// Evidence: ev_e29430579c77e0d288845aec71df86c56ae26b2a6f2f02ee99704613d71b8adc
WideString * trimLeft(WideString *__return_storage_ptr__,WideString *str)

{
  bool bVar1;
  int32 iVar2;
  wchar *pwVar3;
  WideStringData *this;
  wchar *__dest;
  int local_24;
  
                    /* Unresolved local var: wchar * strBuf@[???]
                       Unresolved local var: int32 endPos@[???] */
  iVar2 = WideString::length(str);
  if (iVar2 == 0) {
    WideString::WideString(__return_storage_ptr__);
  }
  else {
    pwVar3 = WideString::c_str(str);
    iVar2 = WideString::length(str);
                    /* Unresolved local var: int32 pos@[???] */
    for (local_24 = 0; local_24 <= iVar2 + -1; local_24 = local_24 + 1) {
      bVar1 = WideString::isuspace(pwVar3[local_24]);
      if (!bVar1) {
                    /* Unresolved local var: WideStringData * newData@[???] */
        if (local_24 == 0) {
          WideString::WideString(__return_storage_ptr__,str);
          return __return_storage_ptr__;
        }
        iVar2 = WideString::length(str);
        this = WideStringData::createTerminated(iVar2 - local_24);
        iVar2 = WideString::length(str);
        __dest = WideStringData::getBuffer(this);
        memcpy(__dest,pwVar3 + local_24,(iVar2 - local_24) * 4);
        WideString::WideString(__return_storage_ptr__,this);
        return __return_storage_ptr__;
      }
    }
    WideString::WideString(__return_storage_ptr__);
  }
  return __return_storage_ptr__;
}

// Address: 0x809caed
// Name: trimRight
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2093
// Evidence: ev_7c9bfe6ac51bef0c4241676f78414bb1c78c337745d30f8887361620b2a8f1b9
WideString * trimRight(WideString *__return_storage_ptr__,WideString *str)

{
  bool bVar1;
  int32 iVar2;
  wchar *__src;
  WideStringData *this;
  wchar *__dest;
  int local_14;
  
                    /* Unresolved local var: wchar * strBuf@[???]
                       Unresolved local var: int32 endPos@[???] */
  iVar2 = WideString::length(str);
  if (iVar2 == 0) {
    WideString::WideString(__return_storage_ptr__);
  }
  else {
    __src = WideString::c_str(str);
    iVar2 = WideString::length(str);
                    /* Unresolved local var: int32 pos@[???] */
    for (local_14 = iVar2 + -1; -1 < local_14; local_14 = local_14 + -1) {
      bVar1 = WideString::isuspace(__src[local_14]);
      if (!bVar1) {
                    /* Unresolved local var: WideStringData * newData@[???] */
        if (local_14 == iVar2 + -1) {
          WideString::WideString(__return_storage_ptr__,str);
          return __return_storage_ptr__;
        }
        this = WideStringData::createTerminated(local_14 + 1);
        __dest = WideStringData::getBuffer(this);
        memcpy(__dest,__src,(local_14 + 1) * 4);
        WideString::WideString(__return_storage_ptr__,this);
        return __return_storage_ptr__;
      }
    }
    WideString::WideString(__return_storage_ptr__);
  }
  return __return_storage_ptr__;
}

// Address: 0x809cbf2
// Name: trim
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2117
// Evidence: ev_c806b4de44efe5ecfa3709e43b39a4557c8eaf4436d9fe7145bc2fa614e1b5b3
WideString * trim(WideString *__return_storage_ptr__,WideString *str)

{
  WideString *str_00;
  WideString local_10;
  
  trimRight(&local_10,str);
  str_00 = &local_10;
  trimLeft(__return_storage_ptr__,str_00);
  WideString::~WideString(&local_10,(int)str_00);
  return __return_storage_ptr__;
}

// Address: 0x809cc42
// Name: WideString::concat
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2122
// Evidence: ev_142e79b46b3b51f1d243fb19a659cc89137f764c3d58475f0fb823ec3a7fc07c
WideString * WideString::concat(WideString *__return_storage_ptr__,wchar *src1,wchar *src2)

{
  size_t len2;
  size_t len1;
  
  len2 = wcslen(src2);
  len1 = wcslen(src1);
  concat(__return_storage_ptr__,src1,len1,src2,len2);
  return __return_storage_ptr__;
}

// Address: 0x809cc9a
// Name: WideString::concat
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2128
// Evidence: ev_a5c8d60ca70a129a81989ec24765847289989487f230ab29d4946d12e9f7fcb8
WideString *
WideString::concat(WideString *__return_storage_ptr__,wchar *src1,int32 len1,wchar *src2,int32 len2)

{
  WideStringData *this;
  wchar *pwVar1;
  
                    /* Unresolved local var: WideStringData * newData@[???] */
  if (len1 + len2 == 0) {
    WideString(__return_storage_ptr__);
  }
  else {
    this = WideStringData::createTerminated(len1 + len2);
    pwVar1 = WideStringData::getBuffer(this);
    memcpy(pwVar1,src1,len1 * 4);
    pwVar1 = WideStringData::getBuffer(this);
    memcpy(pwVar1 + len1,src2,len2 * 4);
    WideString(__return_storage_ptr__,this);
  }
  return __return_storage_ptr__;
}

// Address: 0x809cd4a
// Name: WideString::concat
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2141
// Evidence: ev_fbb7a327f624a1e654f7ce5d1397afcfdf0394e32b926bf75a283617b121bf68
WideString * WideString::concat(WideString *__return_storage_ptr__,WideString *src1,wchar *src2)

{
  size_t len2;
  
  len2 = wcslen(src2);
  concat(__return_storage_ptr__,src1,src2,len2);
  return __return_storage_ptr__;
}

// Address: 0x809cd90
// Name: WideString::concat
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2146
// Evidence: ev_204386cce6972547b8b38c7b8244800c39d805b0cb16ae4a82eb6a2e43b3b353
WideString *
WideString::concat(WideString *__return_storage_ptr__,WideString *src1,wchar *src2,int32 len2)

{
  int32 iVar1;
  wchar *src1_00;
  
  iVar1 = length(src1);
  if (iVar1 == 0) {
    WideString(__return_storage_ptr__,src2,len2);
  }
  else if (len2 == 0) {
    WideString(__return_storage_ptr__,src1);
  }
  else {
    iVar1 = length(src1);
    src1_00 = c_str(src1);
    concat(__return_storage_ptr__,src1_00,iVar1,src2,len2);
  }
  return __return_storage_ptr__;
}

// Address: 0x809ce30
// Name: WideString::concat
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2157
// Evidence: ev_78b2745f24a84c6edfe6f25ffb31332de2caed0cc65bfed8909b7ee0d121ae65
WideString *
WideString::concat(WideString *__return_storage_ptr__,WideString *src1,WideString *src2)

{
  int32 iVar1;
  wchar *src2_00;
  int32 len1;
  wchar *src1_00;
  
  iVar1 = length(src1);
  if (iVar1 == 0) {
    WideString(__return_storage_ptr__,src2);
  }
  else {
    iVar1 = length(src2);
    if (iVar1 == 0) {
      WideString(__return_storage_ptr__,src1);
    }
    else {
      iVar1 = length(src2);
      src2_00 = c_str(src2);
      len1 = length(src1);
      src1_00 = c_str(src1);
      concat(__return_storage_ptr__,src1_00,len1,src2_00,iVar1);
    }
  }
  return __return_storage_ptr__;
}

// Address: 0x809cef2
// Name: WideString::concat
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2168
// Evidence: ev_25414861541e13e06f6c2f286edcdc1b155c412ac240b765d651892e85bf09b8
WideString * WideString::concat(WideString *__return_storage_ptr__,WideString *src1,wchar src2)

{
  int32 iVar1;
  WideStringData *this;
  wchar *pwVar2;
  wchar *__dest;
  
                    /* Unresolved local var: WideStringData * newData@[???] */
  iVar1 = length(src1);
  if (iVar1 == 0) {
    WideString(__return_storage_ptr__,src2);
  }
  else if (src2 == 0) {
    WideString(__return_storage_ptr__,src1);
  }
  else {
    iVar1 = length(src1);
    this = WideStringData::createTerminated(iVar1 + 1);
    iVar1 = length(src1);
    pwVar2 = c_str(src1);
    __dest = WideStringData::getBuffer(this);
    memcpy(__dest,pwVar2,iVar1 * 4);
    pwVar2 = WideStringData::getBuffer(this);
    iVar1 = length(src1);
    pwVar2[iVar1] = src2;
    WideString(__return_storage_ptr__,this);
  }
  return __return_storage_ptr__;
}

// Address: 0x809cfda
// Name: WideString::concat
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2184
// Evidence: ev_ca083f03de5cc57c389195cbbe4a64ae24342baeefd9d0afe1edb79a44d621b9
WideString * WideString::concat(WideString *__return_storage_ptr__,wchar *src1,WideString *src2)

{
  size_t len1;
  
  len1 = wcslen(src1);
  concat(__return_storage_ptr__,src1,len1,src2);
  return __return_storage_ptr__;
}

// Address: 0x809d020
// Name: WideString::concat
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2189
// Evidence: ev_6c30986511831cd4589f2736175dca5f9662ad8e2968dce3e60b841d91d27068
WideString *
WideString::concat(WideString *__return_storage_ptr__,wchar *src1,int32 len1,WideString *src2)

{
  int32 iVar1;
  wchar *src2_00;
  
  if (len1 == 0) {
    WideString(__return_storage_ptr__,src2);
  }
  else {
    iVar1 = length(src2);
    if (iVar1 == 0) {
      WideString(__return_storage_ptr__,src1,len1);
    }
    else {
      iVar1 = length(src2);
      src2_00 = c_str(src2);
      concat(__return_storage_ptr__,src1,len1,src2_00,iVar1);
    }
  }
  return __return_storage_ptr__;
}

// Address: 0x809d0c0
// Name: WideString::concat
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2200
// Evidence: ev_ea3e0009ece4ac086b26fc961989f0aa969ef151cad60551bbb92639ba4e96fd
WideString * WideString::concat(WideString *__return_storage_ptr__,wchar src1,WideString *src2)

{
  int32 iVar1;
  WideStringData *this;
  wchar *pwVar2;
  wchar *pwVar3;
  
                    /* Unresolved local var: WideStringData * newData@[???] */
  if (src1 == 0) {
    WideString(__return_storage_ptr__,src2);
  }
  else {
    iVar1 = length(src2);
    if (iVar1 == 0) {
      WideString(__return_storage_ptr__,src1);
    }
    else {
      iVar1 = length(src2);
      this = WideStringData::createTerminated(iVar1 + 1);
      pwVar2 = WideStringData::getBuffer(this);
      *pwVar2 = src1;
      iVar1 = length(src2);
      pwVar2 = c_str(src2);
      pwVar3 = WideStringData::getBuffer(this);
      memcpy(pwVar3 + 1,pwVar2,iVar1 * 4);
      WideString(__return_storage_ptr__,this);
    }
  }
  return __return_storage_ptr__;
}

// Address: 0x809d194
// Name: WideString::pattern
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2216
// Evidence: ev_6dcf441d2e3ef81f74a638dcf13c6e8331a9d30459404bf48061ca9f160ccaab
WideString * WideString::pattern(WideString *__return_storage_ptr__,wchar *pattern,int32 count)

{
  size_t sVar1;
  WideStringData *this;
  wchar *local_14;
  int local_10;
  
                    /* Unresolved local var: int32 patternLen@[???]
                       Unresolved local var: WideStringData * newData@[???]
                       Unresolved local var: wchar * buffer@[???] */
  sVar1 = wcslen(pattern);
  if ((sVar1 == 0) || (count < 1)) {
    WideString(__return_storage_ptr__);
  }
  else {
    this = WideStringData::createTerminated(sVar1 * count);
    local_14 = WideStringData::getBuffer(this);
                    /* Unresolved local var: int32 i@[???] */
    for (local_10 = 0; local_10 < count; local_10 = local_10 + 1) {
      memcpy(local_14,pattern,sVar1 << 2);
      local_14 = local_14 + sVar1;
    }
    WideString(__return_storage_ptr__,this);
  }
  return __return_storage_ptr__;
}

// Address: 0x809d240
// Name: WideString::format
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2232
// Evidence: ev_da951ff45b4ff30f532e8961cb01bc441c5308616360270ef489e637d657b6f0
WideString * WideString::format(WideString *__return_storage_ptr__,wchar *formatStr,...)

{
  int length;
  WideStringData *this;
  wchar_t *buffer;
  
                    /* Unresolved local var: va_list argList@[???]
                       Unresolved local var: int32 length@[???]
                       Unresolved local var: WideStringData * newData@[???] */
  length = vswprintf((wchar_t *)0x0,0,formatStr,&stack0x0000000c);
  if (length == 0) {
    WideString(__return_storage_ptr__);
  }
  else {
    this = WideStringData::create(length);
    buffer = WideStringData::getBuffer(this);
    ss_vswprintf(buffer,length + 1,formatStr,&stack0x0000000c);
    WideString(__return_storage_ptr__,this);
  }
  return __return_storage_ptr__;
}

// Address: 0x809d2e4
// Name: WideString::vformat
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2250
// Evidence: ev_9e4d501e6759e7e61cd438dfe31ffb39ed99bd0a9f945afb5a826b75dcff4f2a
WideString *
WideString::vformat(WideString *__return_storage_ptr__,wchar *formatStr,va_list argList)

{
  int length;
  WideStringData *this;
  wchar_t *buffer;
  
                    /* Unresolved local var: int32 length@[???]
                       Unresolved local var: WideStringData * newData@[???] */
  length = vswprintf((wchar_t *)0x0,0,formatStr,argList);
  if (length == 0) {
    WideString(__return_storage_ptr__);
  }
  else {
    this = WideStringData::create(length);
    buffer = WideStringData::getBuffer(this);
    ss_vswprintf(buffer,length + 1,formatStr,argList);
    WideString(__return_storage_ptr__,this);
  }
  return __return_storage_ptr__;
}

// Address: 0x809d380
// Name: WideString::tokenize
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2296
// Evidence: ev_afbc38400633f5ec63fddef683bba008ed5c229728b548371873f4e22eb97b1b
int32 WideString::tokenize
                (WideString *str,vector<WideString,_std::allocator<WideString>_> *tokenVector)

{
  int32 iVar1;
  
  iVar1 = tokenize(str,tokenVector,(wchar *)&DAT_0815e1e8,(wchar *)&DAT_0815e1dc,false);
  return iVar1;
}

// Address: 0x809d3b2
// Name: WideString::tokenize
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2302
// Evidence: ev_7064842642767261e194ec8c67cb37322c137bd1b5f338c040a4e7f7a8af734c
int32 WideString::tokenize
                (WideString *str,vector<WideString,_std::allocator<WideString>_> *tokenVector,
                wchar *dropDelimiters,wchar *returnDelimiters,bool isKeepEmptyToken)

{
  bool bVar1;
  WideString *pWVar2;
  WideString local_4c;
  WideString local_48;
  WideString local_44;
  WideString local_40;
  WideString local_3c;
  WideString local_38;
  wchar *local_34;
  int local_30;
  int local_2c;
  int local_28;
  int local_24;
  int local_20;
  int *local_1c;
  int *local_18;
  int local_14;
  int local_10;
  
                    /* Unresolved local var: wchar * strBuf@[???]
                       Unresolved local var: int32 strLen@[???]
                       Unresolved local var: int32 nextTokenStartIdx@[???]
                       Unresolved local var: int32 tokenCount@[???] */
  local_34 = c_str(str);
  local_30 = length(str);
  local_2c = 0;
  local_28 = 0;
                    /* Unresolved local var: int32 i@[???] */
  for (local_24 = 0; local_24 < local_30; local_24 = local_24 + 1) {
                    /* Unresolved local var: wchar c@[???]
                       Unresolved local var: wchar * d0@[???]
                       Unresolved local var: wchar * d1@[???] */
    local_20 = local_34[local_24];
    local_1c = dropDelimiters;
    while( true ) {
      if ((*local_1c == 0) || (*local_1c == local_20)) {
        bVar1 = false;
      }
      else {
        bVar1 = true;
      }
      if (!bVar1) break;
      local_1c = local_1c + 1;
    }
    if (*local_1c == 0) {
      local_18 = returnDelimiters;
      while( true ) {
        if ((*local_18 == 0) || (*local_18 == local_20)) {
          bVar1 = false;
        }
        else {
          bVar1 = true;
        }
        if (!bVar1) break;
        local_18 = local_18 + 1;
      }
      if (*local_18 != 0) {
                    /* Unresolved local var: int32 newLen@[???] */
        local_10 = local_24 - local_2c;
        if (local_10 == 0) {
          if (isKeepEmptyToken) {
            WideString(&local_44);
            pWVar2 = &local_44;
                    /* try { // try from 0809d58c to 0809d590 has its CatchHandler @ 0809d593 */
            std::vector<WideString,_std::allocator<WideString>_>::push_back(tokenVector,pWVar2);
            ~WideString(&local_44,(int)pWVar2);
            local_28 = local_28 + 1;
          }
        }
        else {
          mid(&local_40,str,local_2c,local_10);
          pWVar2 = &local_40;
                    /* try { // try from 0809d5ef to 0809d5f3 has its CatchHandler @ 0809d5f6 */
          std::vector<WideString,_std::allocator<WideString>_>::push_back(tokenVector,pWVar2);
          ~WideString(&local_40,(int)pWVar2);
          local_28 = local_28 + 1;
        }
        WideString(&local_3c,*local_18);
        pWVar2 = &local_3c;
                    /* try { // try from 0809d641 to 0809d645 has its CatchHandler @ 0809d648 */
        std::vector<WideString,_std::allocator<WideString>_>::push_back(tokenVector,pWVar2);
        ~WideString(&local_3c,(int)pWVar2);
        local_28 = local_28 + 1;
        local_2c = local_24 + 1;
      }
    }
    else {
                    /* Unresolved local var: int32 newLen@[???] */
      local_14 = local_24 - local_2c;
      if (local_14 == 0) {
        if (isKeepEmptyToken) {
          WideString(&local_4c);
          pWVar2 = &local_4c;
                    /* try { // try from 0809d477 to 0809d47b has its CatchHandler @ 0809d47e */
          std::vector<WideString,_std::allocator<WideString>_>::push_back(tokenVector,pWVar2);
          ~WideString(&local_4c,(int)pWVar2);
          local_28 = local_28 + 1;
        }
      }
      else {
        mid(&local_48,str,local_2c,local_14);
        pWVar2 = &local_48;
                    /* try { // try from 0809d4da to 0809d4de has its CatchHandler @ 0809d4e1 */
        std::vector<WideString,_std::allocator<WideString>_>::push_back(tokenVector,pWVar2);
        ~WideString(&local_48,(int)pWVar2);
        local_28 = local_28 + 1;
      }
      local_2c = local_24 + 1;
    }
  }
  if (local_2c != local_30) {
    mid(&local_38,str,local_2c,local_30 - local_2c);
    pWVar2 = &local_38;
                    /* try { // try from 0809d6cd to 0809d6d1 has its CatchHandler @ 0809d6d4 */
    std::vector<WideString,_std::allocator<WideString>_>::push_back(tokenVector,pWVar2);
    ~WideString(&local_38,(int)pWVar2);
    local_28 = local_28 + 1;
  }
  return local_28;
}

// Address: 0x809d70c
// Name: WideString::tokenizeNewLine
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2373
// Evidence: ev_87e2b0df1fe1ff55351daf74dcc42afacf34b003252e735ad5123338fd3085b1
int32 WideString::tokenizeNewLine
                (WideString *str,vector<WideString,_std::allocator<WideString>_> *tokenVector)

{
  WideString *pWVar1;
  WideString local_38;
  WideString local_34;
  WideString local_30;
  WideString local_2c;
  wchar *local_28;
  int local_24;
  int local_20;
  int local_1c;
  int local_18;
  int local_14;
  int local_10;
  
                    /* Unresolved local var: wchar * strBuf@[???]
                       Unresolved local var: int32 strLen@[???]
                       Unresolved local var: int32 nextStartIdx@[???]
                       Unresolved local var: int32 lastNewLineIdx@[???]
                       Unresolved local var: int32 tokenCount@[???] */
  local_28 = c_str(str);
  local_24 = length(str);
  local_20 = 0;
  local_1c = -1;
  local_18 = 0;
                    /* Unresolved local var: int32 i@[???] */
  for (local_14 = 0; local_14 < local_24; local_14 = local_14 + 1) {
                    /* Unresolved local var: wchar c@[???] */
    local_10 = local_28[local_14];
    if (local_10 == 0xd) {
      mid(&local_38,str,local_20,local_14 - local_20);
      pWVar1 = &local_38;
                    /* try { // try from 0809d79e to 0809d7a2 has its CatchHandler @ 0809d7a5 */
      std::vector<WideString,_std::allocator<WideString>_>::push_back(tokenVector,pWVar1);
      ~WideString(&local_38,(int)pWVar1);
      if (local_28[local_14 + 1] == 10) {
        local_14 = local_14 + 1;
      }
      local_20 = local_14 + 1;
      local_1c = local_14;
    }
    else if (local_10 == 10) {
      mid(&local_34,str,local_20,local_14 - local_20);
      pWVar1 = &local_34;
                    /* try { // try from 0809d82e to 0809d832 has its CatchHandler @ 0809d835 */
      std::vector<WideString,_std::allocator<WideString>_>::push_back(tokenVector,pWVar1);
      ~WideString(&local_34,(int)pWVar1);
      local_20 = local_14 + 1;
      local_1c = local_14;
    }
  }
  if (local_20 == local_24) {
    if (local_24 + -1 == local_1c) {
      WideString(&local_2c);
      pWVar1 = &local_2c;
                    /* try { // try from 0809d912 to 0809d916 has its CatchHandler @ 0809d919 */
      std::vector<WideString,_std::allocator<WideString>_>::push_back(tokenVector,pWVar1);
      ~WideString(&local_2c,(int)pWVar1);
      local_18 = local_18 + 1;
    }
  }
  else {
    mid(&local_30,str,local_20,local_24 - local_20);
    pWVar1 = &local_30;
                    /* try { // try from 0809d8bc to 0809d8c0 has its CatchHandler @ 0809d8c3 */
    std::vector<WideString,_std::allocator<WideString>_>::push_back(tokenVector,pWVar1);
    ~WideString(&local_30,(int)pWVar1);
    local_18 = local_18 + 1;
  }
  return local_18;
}

// Address: 0x809d950
// Name: WideString::join
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2419
// Evidence: ev_5306d3c7115b012f88c15266dc8af840cad1769952a2756f376dbf0a86b58855
WideString *
WideString::join(WideString *__return_storage_ptr__,
                vector<WideString,_std::allocator<WideString>_> *tokenVector,
                WideString *separatorStr)

{
  size_t __n;
  bool bVar1;
  size_t sVar2;
  int32 iVar3;
  wchar *__src;
  undefined1 local_50 [8];
  undefined1 local_48 [8];
  __normal_iterator<const_WideString*,_std::vector<WideString,_std::allocator<WideString>_>_>
  local_40;
  vector<WideString,_std::allocator<WideString>_> local_3c;
  int local_30;
  int local_2c;
  WideStringData *local_28;
  wchar *local_24;
  byte local_1d;
  WideString *local_1c;
  byte local_15;
  WideString *local_14;
  int32 local_10;
  
                    /* Unresolved local var: wchar * separatorStrSrc@[???]
                       Unresolved local var: int32 separatorStrLen@[???]
                       Unresolved local var: int32 totalLength@[???]
                       Unresolved local var: WideStringData * newData@[???]
                       Unresolved local var: wchar * newDataBuf@[???] */
  bVar1 = std::vector<WideString,_std::allocator<WideString>_>::empty(tokenVector);
  if (bVar1) {
    WideString(__return_storage_ptr__);
  }
  else {
    local_3c.super__Vector_base<WideString,_std::allocator<WideString>_>._M_impl._M_end_of_storage =
         (WideString *)c_str(separatorStr);
    local_30 = length(separatorStr);
    sVar2 = std::vector<WideString,_std::allocator<WideString>_>::size(tokenVector);
    local_2c = (sVar2 - 1) * local_30;
                    /* Unresolved local var: bool token_runOnce@[???] */
    local_1d = 0;
                    /* Unresolved local var:
                       __normal_iterator<const_WideString*,_std::vector<WideString,_std::allocator<WideString>_>_>
                       token_iterator@[???]
                       Unresolved local var:
                       __normal_iterator<const_WideString*,_std::vector<WideString,_std::allocator<WideString>_>_>
                       token_iteratorEnd@[???] */
    std::vector<WideString,_std::allocator<WideString>_>::begin
              ((vector<WideString,_std::allocator<WideString>_> *)(local_48 + 4));
    std::vector<WideString,_std::allocator<WideString>_>::end
              ((vector<WideString,_std::allocator<WideString>_> *)local_48);
    while( true ) {
      bVar1 = __gnu_cxx::
              operator!=<const_WideString*,_std::vector<WideString,_std::allocator<WideString>_>_>
                        ((__normal_iterator<const_WideString*,_std::vector<WideString,_std::allocator<WideString>_>_>
                          *)(local_48 + 4),
                         (__normal_iterator<const_WideString*,_std::vector<WideString,_std::allocator<WideString>_>_>
                          *)local_48);
      if ((bVar1) && (local_1d = local_1d ^ 1, local_1d != 0)) {
        bVar1 = true;
      }
      else {
        bVar1 = false;
      }
      if (!bVar1) break;
                    /* Unresolved local var: WideString * token@[???] */
      local_1c = __gnu_cxx::
                 __normal_iterator<const_WideString*,_std::vector<WideString,_std::allocator<WideString>_>_>
                 ::operator*((__normal_iterator<const_WideString*,_std::vector<WideString,_std::allocator<WideString>_>_>
                              *)(local_48 + 4));
      while (local_1d != 0) {
        iVar3 = length(local_1c);
        local_2c = local_2c + iVar3;
        local_1d = 0;
      }
      __gnu_cxx::
      __normal_iterator<const_WideString*,_std::vector<WideString,_std::allocator<WideString>_>_>::
      operator++(&local_40,(int)(local_48 + 4));
    }
    if (local_2c == 0) {
      WideString(__return_storage_ptr__);
    }
    else {
      local_28 = WideStringData::createTerminated(local_2c);
      local_24 = WideStringData::getBuffer(local_28);
                    /* Unresolved local var: bool token_runOnce@[???] */
      local_15 = 0;
                    /* Unresolved local var:
                       __normal_iterator<const_WideString*,_std::vector<WideString,_std::allocator<WideString>_>_>
                       token_iterator@[???]
                       Unresolved local var:
                       __normal_iterator<const_WideString*,_std::vector<WideString,_std::allocator<WideString>_>_>
                       token_iteratorEnd@[???] */
      std::vector<WideString,_std::allocator<WideString>_>::begin
                ((vector<WideString,_std::allocator<WideString>_> *)(local_50 + 4));
      std::vector<WideString,_std::allocator<WideString>_>::end
                ((vector<WideString,_std::allocator<WideString>_> *)local_50);
      while( true ) {
        bVar1 = __gnu_cxx::
                operator!=<const_WideString*,_std::vector<WideString,_std::allocator<WideString>_>_>
                          ((__normal_iterator<const_WideString*,_std::vector<WideString,_std::allocator<WideString>_>_>
                            *)(local_50 + 4),
                           (__normal_iterator<const_WideString*,_std::vector<WideString,_std::allocator<WideString>_>_>
                            *)local_50);
        if ((bVar1) && (local_15 = local_15 ^ 1, local_15 != 0)) {
          bVar1 = true;
        }
        else {
          bVar1 = false;
        }
        if (!bVar1) break;
                    /* Unresolved local var: WideString * token@[???] */
        local_14 = __gnu_cxx::
                   __normal_iterator<const_WideString*,_std::vector<WideString,_std::allocator<WideString>_>_>
                   ::operator*((__normal_iterator<const_WideString*,_std::vector<WideString,_std::allocator<WideString>_>_>
                                *)(local_50 + 4));
        while (local_15 != 0) {
                    /* Unresolved local var: int32 tokenLength@[???] */
          if (local_30 < 1) {
LAB_0809db12:
            bVar1 = false;
          }
          else {
            std::vector<WideString,_std::allocator<WideString>_>::begin(&local_3c);
            bVar1 = __gnu_cxx::
                    operator!=<const_WideString*,_std::vector<WideString,_std::allocator<WideString>_>_>
                              ((__normal_iterator<const_WideString*,_std::vector<WideString,_std::allocator<WideString>_>_>
                                *)(local_50 + 4),
                               (__normal_iterator<const_WideString*,_std::vector<WideString,_std::allocator<WideString>_>_>
                                *)&local_3c);
            if (!bVar1) goto LAB_0809db12;
            bVar1 = true;
          }
          if (bVar1) {
            memcpy(local_24,local_3c.super__Vector_base<WideString,_std::allocator<WideString>_>.
                            _M_impl._M_end_of_storage,local_30 << 2);
            local_24 = local_24 + local_30;
          }
          local_10 = length(local_14);
          __n = local_10 * 4;
          __src = c_str(local_14);
          memcpy(local_24,__src,__n);
          local_24 = local_24 + local_10;
          local_15 = 0;
        }
        __gnu_cxx::
        __normal_iterator<const_WideString*,_std::vector<WideString,_std::allocator<WideString>_>_>
        ::operator++((__normal_iterator<const_WideString*,_std::vector<WideString,_std::allocator<WideString>_>_>
                      *)&local_3c.super__Vector_base<WideString,_std::allocator<WideString>_>.
                         _M_impl._M_finish,(int)(local_50 + 4));
      }
      WideString(__return_storage_ptr__,local_28);
    }
  }
  return __return_storage_ptr__;
}

// Address: 0x809dc00
// Name: WideString::compare
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2456
// Evidence: ev_7bf2492ab7f5fc76a1fb1e104f1b0dd483fb2ea5f60ba4f3b58d10c71a1d93f1
int32 WideString::compare(WideString *src1,wchar *src2)

{
  wchar_t *__s1;
  int iVar1;
  
  __s1 = c_str(src1);
  iVar1 = wcscmp(__s1,src2);
  return iVar1;
}

// Address: 0x809dc22
// Name: WideString::compare
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2461
// Evidence: ev_96ecf6262e956cd53653c2e67ac48ee408d8f25e751d6146b8474aa4cee7e10b
int32 WideString::compare(WideString *src1,WideString *src2)

{
  wchar_t *__s2;
  wchar_t *__s1;
  int iVar1;
  
  __s2 = c_str(src2);
  __s1 = c_str(src1);
  iVar1 = wcscmp(__s1,__s2);
  return iVar1;
}

// Address: 0x809dc54
// Name: WideString::compare
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2466
// Evidence: ev_6aa3c8a1954d0b98506e9afae558b963b64d1682c13018b0730fef718a6b8a42
int32 WideString::compare(wchar *src1,WideString *src2)

{
  wchar_t *__s2;
  int iVar1;
  
  __s2 = c_str(src2);
  iVar1 = wcscmp(src1,__s2);
  return iVar1;
}

// Address: 0x809dc76
// Name: WideString::compareNoCase
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2471
// Evidence: ev_e90982229ec0e0dc52c77863fb65d9225dd25cdb35c5e268139e0b14bdd2382b
int32 WideString::compareNoCase(WideString *src1,wchar *src2)

{
  wchar_t *__s1;
  int iVar1;
  
  __s1 = c_str(src1);
  iVar1 = wcscasecmp(__s1,src2);
  return iVar1;
}

// Address: 0x809dc98
// Name: WideString::compareNoCase
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2476
// Evidence: ev_9b6d566e59d51c5074f573ab0ed2f13dbfef61388ebd07fcdc43fb7d51efd037
int32 WideString::compareNoCase(WideString *src1,WideString *src2)

{
  wchar_t *__s2;
  wchar_t *__s1;
  int iVar1;
  
  __s2 = c_str(src2);
  __s1 = c_str(src1);
  iVar1 = wcscasecmp(__s1,__s2);
  return iVar1;
}

// Address: 0x809dcca
// Name: WideString::compareNoCase
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2481
// Evidence: ev_102de6871f2e9adee2cf89ee6da4b7b3530be2ccd611f582e058fdd988c9a9ba
int32 WideString::compareNoCase(wchar *src1,WideString *src2)

{
  wchar_t *__s2;
  int iVar1;
  
  __s2 = c_str(src2);
  iVar1 = wcscasecmp(src1,__s2);
  return iVar1;
}

// Address: 0x809dcec
// Name: operator+
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2486
// Evidence: ev_827b0dc1f483abe682bbcc6048de2fc5bb4e1cd89a8e2c9e881d70a5621b19da
WideString * operator+(WideString *__return_storage_ptr__,WideString *src1,wchar *src2)

{
  WideString::concat(__return_storage_ptr__,src1,src2);
  return __return_storage_ptr__;
}

// Address: 0x809dd1c
// Name: operator+
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2491
// Evidence: ev_d28a00de97b6d6e5600e6679771a365f91b9b95df60b9fb81bc2c895ceb11b77
WideString * operator+(WideString *__return_storage_ptr__,WideString *src1,WideString *src2)

{
  WideString::concat(__return_storage_ptr__,src1,src2);
  return __return_storage_ptr__;
}

// Address: 0x809dd4c
// Name: operator+
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2496
// Evidence: ev_8452441edd73c8774e788dd899e7760c61ca00455a0efab0bfbee8b59663b449
WideString * operator+(WideString *__return_storage_ptr__,WideString *src1,wchar src2)

{
  WideString::concat(__return_storage_ptr__,src1,src2);
  return __return_storage_ptr__;
}

// Address: 0x809dd7c
// Name: operator+
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2501
// Evidence: ev_8860032ae10bd249c5653a3cd8e57e4f6b1f6ff6dbc05c7e7e3e27bc7205afcc
WideString * operator+(WideString *__return_storage_ptr__,wchar *src1,WideString *src2)

{
  WideString::concat(__return_storage_ptr__,src1,src2);
  return __return_storage_ptr__;
}

// Address: 0x809ddac
// Name: operator+
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2506
// Evidence: ev_c2a9c5e38585064f13e027738da1b92b4b6983ab75ae606e18ba27953c68bfab
WideString * operator+(WideString *__return_storage_ptr__,wchar src1,WideString *src2)

{
  WideString::concat(__return_storage_ptr__,src1,src2);
  return __return_storage_ptr__;
}

// Address: 0x809dddc
// Name: operator==
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2511
// Evidence: ev_c6ccc6dd1b386a50452f16b646feda30eea4e0dfc6ef235a455788ef1bf335d0
bool operator==(WideString *src1,wchar *src2)

{
  wchar wVar1;
  int32 iVar2;
  bool bVar3;
  
  wVar1 = WideString::operator[](src1,0);
  if (wVar1 == *src2) {
    iVar2 = WideString::compare(src1,src2);
    bVar3 = iVar2 == 0;
  }
  else {
    bVar3 = false;
  }
  return bVar3;
}

// Address: 0x809de23
// Name: operator==
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2518
// Evidence: ev_48dbd5815d4cd804096aa3d929a825339635da6ebd421de876a21b09357d9120
bool operator==(WideString *src1,WideString *src2)

{
  int32 iVar1;
  int32 iVar2;
  wchar wVar3;
  wchar wVar4;
  bool bVar5;
  
  iVar1 = WideString::length(src1);
  iVar2 = WideString::length(src2);
  if (iVar1 == iVar2) {
    wVar3 = WideString::operator[](src1,0);
    wVar4 = WideString::operator[](src2,0);
    if (wVar3 == wVar4) {
      iVar1 = WideString::compare(src1,src2);
      bVar5 = iVar1 == 0;
    }
    else {
      bVar5 = false;
    }
  }
  else {
    bVar5 = false;
  }
  return bVar5;
}

// Address: 0x809dea7
// Name: operator==
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2526
// Evidence: ev_471409a9b1e886cfaa0d02dd4ea30ccfe5560404fd31baa893727a7b95a4b1cd
bool operator==(wchar *src1,WideString *src2)

{
  int iVar1;
  wchar wVar2;
  int32 iVar3;
  bool bVar4;
  
  iVar1 = *src1;
  wVar2 = WideString::operator[](src2,0);
  if (iVar1 == wVar2) {
    iVar3 = WideString::compare(src1,src2);
    bVar4 = iVar3 == 0;
  }
  else {
    bVar4 = false;
  }
  return bVar4;
}

// Address: 0x809def3
// Name: operator!=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2533
// Evidence: ev_1d9153edc6ce1c99d89b9e01b6d894fd40e118195ba2272c0399e400ae73cb7d
bool operator!=(WideString *src1,wchar *src2)

{
  int32 iVar1;
  
  iVar1 = WideString::compare(src1,src2);
  return iVar1 != 0;
}

// Address: 0x809df12
// Name: operator!=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2538
// Evidence: ev_e07f57c34be7e7b48f935d030ecbd9e4493b1d7e658111c71633451d746c2b71
bool operator!=(WideString *src1,WideString *src2)

{
  int32 iVar1;
  
  iVar1 = WideString::compare(src1,src2);
  return iVar1 != 0;
}

// Address: 0x809df31
// Name: operator!=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2543
// Evidence: ev_96bc25c9d861d0180c61ae501f8a4fbaee24b0213214f55b61015a40e984f69a
bool operator!=(wchar *src1,WideString *src2)

{
  int32 iVar1;
  
  iVar1 = WideString::compare(src1,src2);
  return iVar1 != 0;
}

// Address: 0x809df50
// Name: operator<
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2548
// Evidence: ev_2a1157cf6a7d0e3eb3f6a3a664058a7c38677470c49bf5d18c3fdc2e0fc6e441
bool operator<(WideString *src1,wchar *src2)

{
  int32 iVar1;
  
  iVar1 = WideString::compare(src1,src2);
  return SUB41((uint)iVar1 >> 0x1f,0);
}

// Address: 0x809df6d
// Name: operator<
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2553
// Evidence: ev_cdf1acffd23a28fa0b044cacdd416b39e0f0623f21bde9db5bc57cfd7f157f46
bool operator<(WideString *src1,WideString *src2)

{
  int32 iVar1;
  
  iVar1 = WideString::compare(src1,src2);
  return SUB41((uint)iVar1 >> 0x1f,0);
}

// Address: 0x809df8a
// Name: operator<
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2558
// Evidence: ev_f67841b95e1019ac41a401078758f477a2599c469eef84e66ff5614de5793290
bool operator<(wchar *src1,WideString *src2)

{
  int32 iVar1;
  
  iVar1 = WideString::compare(src1,src2);
  return SUB41((uint)iVar1 >> 0x1f,0);
}

// Address: 0x809dfa7
// Name: operator<=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2563
// Evidence: ev_08c0cf934c1cbc065662a6d40a929e618aa7024ab4e9a47857a50f9f88915916
bool operator<=(WideString *src1,wchar *src2)

{
  int32 iVar1;
  
  iVar1 = WideString::compare(src1,src2);
  return iVar1 < 1;
}

// Address: 0x809dfc6
// Name: operator<=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2568
// Evidence: ev_e4d9e223276d7598e0ba1e9d90eb9dc2ee79e65e2e0c1b0f86542c1632896f41
bool operator<=(WideString *src1,WideString *src2)

{
  int32 iVar1;
  
  iVar1 = WideString::compare(src1,src2);
  return iVar1 < 1;
}

// Address: 0x809dfe5
// Name: operator<=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2573
// Evidence: ev_fecba352ace2f4d62ac1228bf0bad9b33ecc20d35bb6dd2a5b266d2be0c4d3fb
bool operator<=(wchar *src1,WideString *src2)

{
  int32 iVar1;
  
  iVar1 = WideString::compare(src1,src2);
  return iVar1 < 1;
}

// Address: 0x809e004
// Name: operator>
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2578
// Evidence: ev_1b4fdbc9c20e9b3c0b50c796b3b872879d93012005c85d0a83bd4b3a9c9c883e
bool operator>(WideString *src1,wchar *src2)

{
  int32 iVar1;
  
  iVar1 = WideString::compare(src1,src2);
  return 0 < iVar1;
}

// Address: 0x809e023
// Name: operator>
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2583
// Evidence: ev_a312d11ceeed10a14d5df11babf1daf5677c69baa6c2281a8eb9aefde6cd95e0
bool operator>(WideString *src1,WideString *src2)

{
  int32 iVar1;
  
  iVar1 = WideString::compare(src1,src2);
  return 0 < iVar1;
}

// Address: 0x809e042
// Name: operator>
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2588
// Evidence: ev_5c49c7e9a84088147d103ed346d3fb593b2f69cf679d758cfecb4c1b85840021
bool operator>(wchar *src1,WideString *src2)

{
  int32 iVar1;
  
  iVar1 = WideString::compare(src1,src2);
  return 0 < iVar1;
}

// Address: 0x809e061
// Name: operator>=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2593
// Evidence: ev_e85fe2d392696e64ddb105768aeba9e0c409b0a80de9e047cf658f675a827db6
bool operator>=(WideString *src1,wchar *src2)

{
  int32 iVar1;
  
  iVar1 = WideString::compare(src1,src2);
  return (bool)((byte)~(byte)((uint)iVar1 >> 0x18) >> 7);
}

// Address: 0x809e080
// Name: operator>=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2598
// Evidence: ev_448ad6c510b6026f82e33f6b486d8381e4578dc115eac545cb9993577f0daeac
bool operator>=(WideString *src1,WideString *src2)

{
  int32 iVar1;
  
  iVar1 = WideString::compare(src1,src2);
  return (bool)((byte)~(byte)((uint)iVar1 >> 0x18) >> 7);
}

// Address: 0x809e09f
// Name: operator>=
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2603
// Evidence: ev_4621ce672d95a9774fe2cfdfea4ad238f55fb3e04633177c549109ea1ab91b6d
bool operator>=(wchar *src1,WideString *src2)

{
  int32 iVar1;
  
  iVar1 = WideString::compare(src1,src2);
  return (bool)((byte)~(byte)((uint)iVar1 >> 0x18) >> 7);
}

// Address: 0x809e0be
// Name: WideString::isuspace
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2608
// Evidence: ev_b43c248ae4068c2be8b25c109bf61f571bf47ea29abbbe946f901702926756dc
bool WideString::isuspace(wchar ch)

{
  bool bVar1;
  
  if ((((((ch == 9) || (ch == 10)) || (ch == 0xb)) ||
       (((ch == 0xc || (ch == 0xd)) || ((ch == 0x20 || ((ch == 0xa0 || (ch == 0x2000)))))))) ||
      ((ch == 0x2001 ||
       ((((((ch == 0x2002 || (ch == 0x2003)) || (ch == 0x2004)) ||
          ((ch == 0x2005 || (ch == 0x2006)))) ||
         ((ch == 0x2007 || ((ch == 0x2008 || (ch == 0x2009)))))) || (ch == 0x200a)))))) ||
     ((((ch == 0x200b || (ch == 0x202f)) || (ch == 0x205f)) || ((ch == 0x3000 || (ch == 0xfeff))))))
  {
    bVar1 = true;
  }
  else {
    bVar1 = false;
  }
  return bVar1;
}

// Address: 0x809e1ac
// Name: WideString::isupunct
// DWARF: /home/neople/source/Library/Build/Core/../../Include/Core/Strings.cpp:2637
// Evidence: ev_d93f9ba9c73aca12dca63234398355d9ce49825ed5120d938731744de71460e0
bool WideString::isupunct(wchar ch)

{
  bool bVar1;
  
  if (((((((((((ch < 0x21) || (0x23 < ch)) && ((ch < 0x25 || (0x2a < ch)))) &&
            ((((((ch < 0x2c || (0x2f < ch)) && (ch != 0x3a)) && ((ch != 0x3b && (ch != 0x3f)))) &&
              (ch != 0x40)) &&
             (((ch < 0x5b || (0x5d < ch)) &&
              ((ch != 0x5f && (((ch != 0x7b && (ch != 0x7d)) && (ch != 0xa1)))))))))) &&
           (((ch != 0xab && (ch != 0xad)) && ((ch != 0xb7 && ((ch != 0xbb && (ch != 0xbf)))))))) &&
          (ch != 0x37e)) && ((ch != 0x387 && (((ch < 0x55a || (0x55f < ch)) && (ch != 0x589)))))) &&
        (((ch != 0x58a && (ch != 0x5be)) &&
         ((ch != 0x5c0 &&
          ((((ch != 0x5c3 && (ch != 0x5c6)) &&
            ((ch != 0x5f3 &&
             ((((ch != 0x5f4 && (ch != 0x60c)) && (ch != 0x60d)) && ((ch != 0x61b && (ch != 0x61e)))
              ))))) && (ch != 0x61f)))))))) &&
       ((((((((ch < 0x66a || (0x66d < ch)) && ((ch != 0x6d4 && ((ch < 0x700 || (0x70d < ch)))))) &&
            ((ch < 0x7f7 || (0x7f9 < ch)))) &&
           ((((((ch != 0x964 && (ch != 0x965)) && (ch != 0x970)) &&
              ((ch != 0xdf4 && ((ch < 0xe4f || (0xe5b < ch)))))) && ((ch < 0xf04 || (0xf12 < ch))))
            && (((ch < 0xf3a || (0xf3d < ch)) && ((ch != 0xf85 && ((ch != 0xfd0 && (ch != 0xfd1)))))
                ))))) && ((ch < 0x104a || (0x104f < ch)))) &&
         (((((ch != 0x10fb && (((ch < 0x1361 || (0x1368 < ch)) && (ch != 0x166d)))) &&
            ((ch != 0x166e && (ch != 0x169b)))) && (ch != 0x169c)) &&
          (((((((ch < 0x16eb || (0x16ed < ch)) && ((ch != 0x1735 && (ch != 0x1736)))) &&
              ((ch < 0x17d4 || (0x17d6 < ch)))) &&
             (((ch < 0x17d8 || (0x17da < ch)) &&
              (((((ch < 0x1800 || (0x180a < ch)) && (ch != 0x1944)) &&
                ((ch != 0x1945 && (ch != 0x19de)))) &&
               ((ch != 0x19df && ((ch != 0x1a1e && (ch != 0x1a1f)))))))))) &&
            ((ch < 0x1b5a || (0x1b60 < ch)))) &&
           (((((ch < 0x2010 || (0x2027 < ch)) && ((ch < 0x2030 || (0x2043 < ch)))) &&
             ((ch < 0x2045 || (0x2051 < ch)))) && ((ch < 0x2053 || (0x205e < ch)))))))))) &&
        ((((ch != 0x207d && (ch != 0x207e)) && (ch != 0x208d)) &&
         (((ch != 0x208e && (ch != 0x2329)) && ((ch != 0x232a && ((ch < 0x2768 || (0x2775 < ch))))))
         )))))) && ((ch < 0x27c5 || (0x27c6 < ch)))) &&
     (((((((ch < 0x27e6 || (0x27eb < ch)) && ((ch < 0x2983 || (0x2998 < ch)))) &&
         (((((((ch < 0x29d8 || (0x29db < ch)) && (ch != 0x29fc)) && (ch != 0x29fd)) &&
            (((ch < 0x2cf9 || (0x2cfc < ch)) && ((ch != 0x2cfe && (ch != 0x2cff)))))) &&
           ((ch < 0x2e00 || (0x2e17 < ch)))) &&
          ((ch != 0x2e1c && ((ch != 0x2e1d && ((ch < 0x3001 || (0x3003 < ch)))))))))) &&
        ((ch < 0x3008 || (0x3011 < ch)))) &&
       ((((((((ch < 0x3014 || (0x301f < ch)) && (ch != 0x3030)) &&
            ((ch != 0x303d && (ch != 0x30a0)))) && (ch != 0x30fb)) &&
          (((ch < 0xa874 || (0xa877 < ch)) && ((ch != 0xfd3e && (ch != 0xfd3f)))))) &&
         ((ch < 0xfe10 || (0xfe19 < ch)))) && ((ch < 0xfe30 || (0xfe52 < ch)))))) &&
      (((((ch < 0xfe54 || (0xfe61 < ch)) && (ch != 0xfe63)) &&
        (((ch != 0xfe68 && (ch != 0xfe6a)) && ((ch != 0xfe6b && ((ch < 0xff01 || (0xff03 < ch)))))))
        ) && (((ch < 0xff05 || (0xff0a < ch)) &&
              (((((ch < 0xff0c || (0xff0f < ch)) && (ch != 0xff1a)) &&
                (((ch != 0xff1b && (ch != 0xff1f)) &&
                 (((ch != 0xff20 && ((ch < 0xff3b || (0xff3d < ch)))) && (ch != 0xff3f)))))) &&
               (((ch != 0xff5b && (ch != 0xff5d)) && ((ch < 0xff5f || (0xff65 < ch)))))))))))))) {
    bVar1 = false;
  }
  else {
    bVar1 = true;
  }
  return bVar1;
}

