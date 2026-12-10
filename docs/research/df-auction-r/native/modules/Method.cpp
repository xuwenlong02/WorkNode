/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80a4ff8
// Name: nsl::IMethod::IMethod
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Method.cpp:21
// Evidence: ev_b68d2c11a5220b3514130c05f7b3ef2d5379b30175338703188a96d4ef059cf7
/* DWARF original prototype: void IMethod(IMethod * this) */

void __thiscall nsl::IMethod::IMethod(IMethod *this)

{
  this->_vptr_IMethod = (_func_int_varargs **)&PTR__IMethod_0815fc08;
  this->m_bInit = false;
  return;
}

// Address: 0x80a500e
// Name: nsl::IMethod::~IMethod
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Method.cpp:26
// Evidence: ev_35e75f34a4c0c69294b90bab25bed1cafa78fa1b63688abe48407ae8b7551219
/* WARNING: Removing unreachable block (ram,0x080a5026) */
/* DWARF original prototype: void ~IMethod(IMethod * this, int __in_chrg) */

void __thiscall nsl::IMethod::~IMethod(IMethod *this,int __in_chrg)

{
  this->_vptr_IMethod = (_func_int_varargs **)&PTR__IMethod_0815fc08;
  return;
}

// Address: 0x80a5034
// Name: nsl::IMethod::~IMethod
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Method.cpp:26
// Evidence: ev_a974b7241ba0a22401b4ef0380293c15119e198942e207c49baf322de51a32c4
/* DWARF original prototype: void ~IMethod(IMethod * this, int __in_chrg) */

void __thiscall nsl::IMethod::~IMethod(IMethod *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  ~IMethod(this,in_stack_ffffffe8);
  operator_delete(this);
  return;
}

// Address: 0x80a5052
// Name: nsl::IMethod::Xor
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Method.cpp:32
// Evidence: ev_612a88ac4a1ff2f557b0cb44f7d25cd66507bdcd1ce1553a06e28271a8fb2bd8
/* DWARF original prototype: void Xor(IMethod * this, char * buff, char * chain) */

void __thiscall nsl::IMethod::Xor(IMethod *this,char *buff,char *chain)

{
  CCryptorException *this_00;
  int local_20;
  
  if (this->m_bInit != true) {
    this_00 = (CCryptorException *)__cxa_allocate_exception(0xc);
                    /* try { // try from 080a5096 to 080a509a has its CatchHandler @ 080a509d */
    CCryptorException::CCryptorException(this_00,"Xor",0x22,sm_szErrorMsg1);
                    /* WARNING: Subroutine does not return */
    __cxa_throw(this_00,&CCryptorException::typeinfo,CCryptorException::~CCryptorException);
  }
                    /* Unresolved local var: int i@[???] */
  for (local_20 = 0; local_20 < this->m_blockSize; local_20 = local_20 + 1) {
    *buff = *chain ^ *buff;
    buff = buff + 1;
    chain = chain + 1;
  }
  return;
}

// Address: 0x80a510a
// Name: nsl::IMethod::SetMode
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Method.cpp:41
// Evidence: ev_312260b7048fe9d97a6022179fef38177f7daf6dd4bd8a2df31e1db3e5e26ea6
/* DWARF original prototype: void SetMode(IMethod * this, int iMode) */

void __thiscall nsl::IMethod::SetMode(IMethod *this,int iMode)

{
  CCryptorException *pCVar1;
  
  if (this->m_bInit != true) {
    pCVar1 = (CCryptorException *)__cxa_allocate_exception(0xc);
                    /* try { // try from 080a514e to 080a5152 has its CatchHandler @ 080a5155 */
    CCryptorException::CCryptorException(pCVar1,"SetMode",0x2b,sm_szErrorMsg1);
                    /* WARNING: Subroutine does not return */
    __cxa_throw(pCVar1,&CCryptorException::typeinfo,CCryptorException::~CCryptorException);
  }
  if ((-1 < iMode) && (iMode < 3)) {
    this->m_iMode = iMode;
    return;
  }
  pCVar1 = (CCryptorException *)__cxa_allocate_exception(0xc);
                    /* try { // try from 080a51be to 080a51c2 has its CatchHandler @ 080a51c5 */
  CCryptorException::CCryptorException(pCVar1,"SetMode",0x2d,sm_szErrorMsg2);
                    /* WARNING: Subroutine does not return */
  __cxa_throw(pCVar1,&CCryptorException::typeinfo,CCryptorException::~CCryptorException);
}

// Address: 0x80a5206
// Name: nsl::IMethod::SetPadding
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Method.cpp:51
// Evidence: ev_e8199f76964421dbfa794e2963010c71c7a8dfa3e1c36397c4831e68e7729076
/* DWARF original prototype: void SetPadding(IMethod * this, int iPadding) */

void __thiscall nsl::IMethod::SetPadding(IMethod *this,int iPadding)

{
  CCryptorException *pCVar1;
  
  if (this->m_bInit != true) {
    pCVar1 = (CCryptorException *)__cxa_allocate_exception(0xc);
                    /* try { // try from 080a524a to 080a524e has its CatchHandler @ 080a5251 */
    CCryptorException::CCryptorException(pCVar1,"SetPadding",0x35,sm_szErrorMsg1);
                    /* WARNING: Subroutine does not return */
    __cxa_throw(pCVar1,&CCryptorException::typeinfo,CCryptorException::~CCryptorException);
  }
  if ((-1 < iPadding) && (iPadding < 3)) {
    this->m_iPadding = iPadding;
    return;
  }
  pCVar1 = (CCryptorException *)__cxa_allocate_exception(0xc);
                    /* try { // try from 080a52ba to 080a52be has its CatchHandler @ 080a52c1 */
  CCryptorException::CCryptorException(pCVar1,"SetPadding",0x37,sm_szErrorMsg3);
                    /* WARNING: Subroutine does not return */
  __cxa_throw(pCVar1,&CCryptorException::typeinfo,CCryptorException::~CCryptorException);
}

// Address: 0x80a5302
// Name: nsl::IMethod::GetKeyLength
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Method.cpp:61
// Evidence: ev_51e718a55abf42c3890045f02dcd5a6fcef65991a3d463709285818a8dc569de
/* DWARF original prototype: int GetKeyLength(IMethod * this) */

int __thiscall nsl::IMethod::GetKeyLength(IMethod *this)

{
  CCryptorException *this_00;
  
  if (this->m_bInit != true) {
    this_00 = (CCryptorException *)__cxa_allocate_exception(0xc);
                    /* try { // try from 080a5346 to 080a534a has its CatchHandler @ 080a534d */
    CCryptorException::CCryptorException(this_00,"GetKeyLength",0x3f,sm_szErrorMsg1);
                    /* WARNING: Subroutine does not return */
    __cxa_throw(this_00,&CCryptorException::typeinfo,CCryptorException::~CCryptorException);
  }
  return this->m_keylength;
}

// Address: 0x80a538c
// Name: nsl::IMethod::GetBlockSize
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Method.cpp:68
// Evidence: ev_adb6f74db80991d706b2ba0d75cf5367e5652bf901d795c54b8cbe3a5ac81764
/* DWARF original prototype: int GetBlockSize(IMethod * this) */

int __thiscall nsl::IMethod::GetBlockSize(IMethod *this)

{
  CCryptorException *this_00;
  
  if (this->m_bInit != true) {
    this_00 = (CCryptorException *)__cxa_allocate_exception(0xc);
                    /* try { // try from 080a53d0 to 080a53d4 has its CatchHandler @ 080a53d7 */
    CCryptorException::CCryptorException(this_00,"GetBlockSize",0x46,sm_szErrorMsg1);
                    /* WARNING: Subroutine does not return */
    __cxa_throw(this_00,&CCryptorException::typeinfo,CCryptorException::~CCryptorException);
  }
  return this->m_blockSize;
}

// Address: 0x80a5416
// Name: nsl::IMethod::GetMode
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Method.cpp:75
// Evidence: ev_e371d94ba4b18be4c9213e5adb94b7816548bab01fe41fc55fbae57ce6abde41
/* DWARF original prototype: int GetMode(IMethod * this) */

int __thiscall nsl::IMethod::GetMode(IMethod *this)

{
  CCryptorException *this_00;
  
  if (this->m_bInit != true) {
    this_00 = (CCryptorException *)__cxa_allocate_exception(0xc);
                    /* try { // try from 080a545a to 080a545e has its CatchHandler @ 080a5461 */
    CCryptorException::CCryptorException(this_00,"GetMode",0x4d,sm_szErrorMsg1);
                    /* WARNING: Subroutine does not return */
    __cxa_throw(this_00,&CCryptorException::typeinfo,CCryptorException::~CCryptorException);
  }
  return this->m_iMode;
}

// Address: 0x80a54a0
// Name: nsl::IMethod::GetPadding
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Method.cpp:82
// Evidence: ev_f5a4dfe87128d9e1591712d2a9b90f01e52cea9083ef3b98742c36c0c179a674
/* DWARF original prototype: int GetPadding(IMethod * this) */

int __thiscall nsl::IMethod::GetPadding(IMethod *this)

{
  CCryptorException *this_00;
  
  if (this->m_bInit != true) {
    this_00 = (CCryptorException *)__cxa_allocate_exception(0xc);
                    /* try { // try from 080a54e4 to 080a54e8 has its CatchHandler @ 080a54eb */
    CCryptorException::CCryptorException(this_00,"GetPadding",0x54,sm_szErrorMsg1);
                    /* WARNING: Subroutine does not return */
    __cxa_throw(this_00,&CCryptorException::typeinfo,CCryptorException::~CCryptorException);
  }
  return this->m_iPadding;
}

// Address: 0x80a552a
// Name: nsl::IMethod::Pad
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Method.cpp:90
// Evidence: ev_b7c31ff251c850ee7d2fdca730f27e37ef2082081889b0469964278558171868
/* DWARF original prototype: int Pad(IMethod * this, char * in, int iLength) */

int __thiscall nsl::IMethod::Pad(IMethod *this,char *in,int iLength)

{
  int iVar1;
  CCryptorException *this_00;
  int iVar2;
  char *local_2c;
  int local_28;
  int local_24;
  int local_20;
  
                    /* Unresolved local var: int iRes@[???] */
  if (this->m_bInit == true) {
    iVar2 = iLength % this->m_blockSize;
    if (iVar2 != 0) {
                    /* Unresolved local var: int iPadded@[???]
                       Unresolved local var: char * pin@[???] */
      iVar2 = this->m_blockSize - iVar2;
      local_2c = in + iLength;
      iVar1 = this->m_iPadding;
      if (iVar1 == 1) {
                    /* Unresolved local var: int i@[???] */
        for (local_24 = 0; local_24 < iVar2; local_24 = local_24 + 1) {
          *local_2c = ' ';
          local_2c = local_2c + 1;
        }
      }
      else if (iVar1 == 2) {
                    /* Unresolved local var: int i@[???] */
        for (local_20 = 0; local_20 < iVar2; local_20 = local_20 + 1) {
          *local_2c = (char)iVar2;
          local_2c = local_2c + 1;
        }
      }
      else if (iVar1 == 0) {
                    /* Unresolved local var: int i@[???] */
        for (local_28 = 0; local_28 < iVar2; local_28 = local_28 + 1) {
          *local_2c = '\0';
          local_2c = local_2c + 1;
        }
      }
      iLength = iLength + iVar2;
    }
    return iLength;
  }
  this_00 = (CCryptorException *)__cxa_allocate_exception(0xc);
                    /* try { // try from 080a556e to 080a5572 has its CatchHandler @ 080a5575 */
  CCryptorException::CCryptorException(this_00,"Pad",0x5c,sm_szErrorMsg1);
                    /* WARNING: Subroutine does not return */
  __cxa_throw(this_00,&CCryptorException::typeinfo,CCryptorException::~CCryptorException);
}

// Address: 0x80a5676
// Name: nsl::IMethod::BytesToWord
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Method.cpp:128
// Evidence: ev_1750fb88347e95fc5365767531e7b2eb134f96d3be4e2619db1655eae058e3a2
void nsl::IMethod::BytesToWord(uchar *pucBytes,uint *ruiWord)

{
  *ruiWord = 0;
  *ruiWord = *ruiWord | (uint)*pucBytes << 0x18;
  *ruiWord = *ruiWord | (uint)pucBytes[1] << 0x10;
  *ruiWord = *ruiWord | (uint)pucBytes[2] << 8;
  *ruiWord = *ruiWord | (uint)pucBytes[3];
  return;
}

// Address: 0x80a56ee
// Name: nsl::IMethod::WordToBytes
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Method.cpp:137
// Evidence: ev_11b662764b9aa1cfbc1dbc1ed9543581af9886817678526f9bf0e210610ef39d
void nsl::IMethod::WordToBytes(uint uiWord,uchar *pucBytes)

{
  *pucBytes = (uchar)(uiWord >> 0x18);
  pucBytes[1] = (uchar)(uiWord >> 0x10);
  pucBytes[2] = (uchar)(uiWord >> 8);
  pucBytes[3] = (uchar)uiWord;
  return;
}

// Address: 0x80a5730
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Method.cpp:144
// Evidence: ev_ba14f49da932b44fe66cd9e2e67a53f454227511e477bd44c1077b6a97ef2a67
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
  }
  return;
}

// Address: 0x80a5770
// Name: _GLOBAL__I__ZN3nsl7IMethod14sm_szErrorMsg1E
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/Method.cpp:144
// Evidence: ev_c207659ca01fc806abb372a78b6024df94f0e3824dab4355bb188ad2d0c07b35
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl7IMethod14sm_szErrorMsg1E(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

