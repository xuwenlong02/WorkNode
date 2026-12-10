/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80b2f94
// Name: nsl::CTEA::CTEA
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TEA.cpp:13
// Evidence: ev_f22a7b86fb855507f8f4d31b835ae169f51ad0b9dc4d4c7191c2a9fb808429d4
/* DWARF original prototype: void CTEA(CTEA * this) */

void __thiscall nsl::CTEA::CTEA(CTEA *this)

{
  IMethod::IMethod(&this->super_IMethod);
  (this->super_IMethod)._vptr_IMethod = (_func_int_varargs **)&PTR__CTEA_081614a8;
  (this->super_IMethod).m_blockSize = 8;
  (this->super_IMethod).m_keylength = 0x10;
  return;
}

// Address: 0x80b2fc4
// Name: nsl::CTEA::Initialize
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TEA.cpp:22
// Evidence: ev_b17e0b30cfd5a802767f3f95d17c6d98daad08e3c3c4f3318cad1bace58cd86f
/* DWARF original prototype: void Initialize(CTEA * this, char * keydata, int keydatalength, char *
   chain, int iMode, int iPadding) */

void __thiscall
nsl::CTEA::Initialize(CTEA *this,char *keydata,int keydatalength,char *chain,int iMode,int iPadding)

{
  CCryptorException *pCVar1;
  int iVar2;
  uchar local_38 [4];
  uchar auStack_34 [4];
  uchar auStack_30 [4];
  uchar auStack_2c [4];
  int local_28;
  int local_24;
  char local_1e;
  char local_1d;
  
                    /* Unresolved local var: int i@[???]
                       Unresolved local var: int j@[???]
                       Unresolved local var: char[16] key@[???]
                       Unresolved local var: bool bSameKey@[???]
                       Unresolved local var: bool bSameChain@[???] */
  if (keydata == (char *)0x0) {
    pCVar1 = (CCryptorException *)__cxa_allocate_exception(0xc);
                    /* try { // try from 080b3000 to 080b3004 has its CatchHandler @ 080b3007 */
    CCryptorException::CCryptorException(pCVar1,"Initialize",0x19,IMethod::sm_szErrorMsg4);
                    /* WARNING: Subroutine does not return */
    __cxa_throw(pCVar1,&CCryptorException::typeinfo,CCryptorException::~CCryptorException);
  }
  if (keydatalength < 1) {
    pCVar1 = (CCryptorException *)__cxa_allocate_exception(0xc);
                    /* try { // try from 080b306a to 080b306e has its CatchHandler @ 080b3071 */
    CCryptorException::CCryptorException(pCVar1,"Initialize",0x1b,IMethod::sm_szErrorMsg5);
                    /* WARNING: Subroutine does not return */
    __cxa_throw(pCVar1,&CCryptorException::typeinfo,CCryptorException::~CCryptorException);
  }
  if ((iMode < 0) || (2 < iMode)) {
    pCVar1 = (CCryptorException *)__cxa_allocate_exception(0xc);
                    /* try { // try from 080b30da to 080b30de has its CatchHandler @ 080b30e1 */
    CCryptorException::CCryptorException(pCVar1,"Initialize",0x1d,IMethod::sm_szErrorMsg2);
                    /* WARNING: Subroutine does not return */
    __cxa_throw(pCVar1,&CCryptorException::typeinfo,CCryptorException::~CCryptorException);
  }
  if ((-1 < iPadding) && (iPadding < 3)) {
    (this->super_IMethod).m_iMode = iMode;
    (this->super_IMethod).m_iPadding = iPadding;
    local_24 = 0;
    for (local_28 = 0; local_28 < (this->super_IMethod).m_keylength; local_28 = local_28 + 1) {
      local_38[local_28] = keydata[local_24];
      local_24 = (local_24 + 1) % keydatalength;
    }
    local_1e = '\0';
    local_1d = '\0';
    if ((this->super_IMethod).m_bInit != false) {
      iVar2 = memcmp(this->m_apchain0,chain,(this->super_IMethod).m_blockSize);
      if (iVar2 == 0) {
        local_1d = '\x01';
      }
      iVar2 = memcmp(this->m_apKey,local_38,(this->super_IMethod).m_keylength);
      if (iVar2 == 0) {
        local_1e = '\x01';
      }
    }
    if (local_1d == '\0') {
      memcpy(this->m_apchain0,chain,(this->super_IMethod).m_blockSize);
      memcpy(this->m_apchain,chain,(this->super_IMethod).m_blockSize);
    }
    else {
      memcpy(this->m_apchain,this->m_apchain0,(this->super_IMethod).m_blockSize);
    }
    if (local_1e == '\0') {
      memcpy(this->m_apKey,local_38,(this->super_IMethod).m_keylength);
      IMethod::BytesToWord(local_38,this->m_auiKey);
      IMethod::BytesToWord(auStack_34,this->m_auiKey + 1);
      IMethod::BytesToWord(auStack_30,this->m_auiKey + 2);
      IMethod::BytesToWord(auStack_2c,this->m_auiKey + 3);
      (this->super_IMethod).m_bInit = true;
    }
    return;
  }
  pCVar1 = (CCryptorException *)__cxa_allocate_exception(0xc);
                    /* try { // try from 080b314a to 080b314e has its CatchHandler @ 080b3151 */
  CCryptorException::CCryptorException(pCVar1,"Initialize",0x1f,IMethod::sm_szErrorMsg3);
                    /* WARNING: Subroutine does not return */
  __cxa_throw(pCVar1,&CCryptorException::typeinfo,CCryptorException::~CCryptorException);
}

// Address: 0x80b333a
// Name: nsl::CTEA::ResetChain
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TEA.cpp:75
// Evidence: ev_f652c31ad3b1bc253eed29f30bbc61770d6df0fdfcb1a36d1c0f7bf779d9a93d
/* DWARF original prototype: void ResetChain(CTEA * this) */

void __thiscall nsl::CTEA::ResetChain(CTEA *this)

{
  CCryptorException *this_00;
  
  if ((this->super_IMethod).m_bInit != true) {
    this_00 = (CCryptorException *)__cxa_allocate_exception(0xc);
                    /* try { // try from 080b337e to 080b3382 has its CatchHandler @ 080b3385 */
    CCryptorException::CCryptorException(this_00,"ResetChain",0x4d,IMethod::sm_szErrorMsg1);
                    /* WARNING: Subroutine does not return */
    __cxa_throw(this_00,&CCryptorException::typeinfo,CCryptorException::~CCryptorException);
  }
  memcpy(this->m_apchain,this->m_apchain0,(this->super_IMethod).m_blockSize);
  return;
}

// Address: 0x80b33e0
// Name: nsl::CTEA::Signature
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TEA.cpp:83
// Evidence: ev_4a9295f7d20f8d5b673ef2fe7fa4861217f5d1390c6898ac87a0e516cc590e69
/* DWARF original prototype: void Signature(CTEA * this, char * pcSig) */

void __thiscall nsl::CTEA::Signature(CTEA *this,char *pcSig)

{
  char *pcVar1;
  char *pcVar2;
  size_t iDataLength;
  uint uVar3;
  uint uVar4;
  bool bVar5;
  CSHA local_94;
  char local_27 [23];
  size_t local_10;
  
                    /* Unresolved local var: char[23] acSigData@[???]
                       Unresolved local var: int iLen@[???]
                       Unresolved local var: CSHA oSHA@[???] */
  pcVar2 = local_27;
  uVar3 = 0x17;
  bVar5 = ((uint)pcVar2 & 1) != 0;
  if (bVar5) {
    local_27[0] = '\0';
    pcVar2 = local_27 + 1;
    uVar3 = 0x16;
  }
  if (((uint)pcVar2 & 2) != 0) {
    pcVar2[0] = '\0';
    pcVar2[1] = '\0';
    pcVar2 = pcVar2 + 2;
    uVar3 = uVar3 - 2;
  }
  uVar4 = 0;
  do {
    pcVar1 = pcVar2 + uVar4;
    pcVar1[0] = '\0';
    pcVar1[1] = '\0';
    pcVar1[2] = '\0';
    pcVar1[3] = '\0';
    uVar4 = uVar4 + 4;
  } while (uVar4 < (uVar3 & 0xfffffffc));
  pcVar2 = pcVar2 + uVar4;
  if ((uVar3 & 2) != 0) {
    pcVar2[0] = '\0';
    pcVar2[1] = '\0';
    pcVar2 = pcVar2 + 2;
  }
  if (!bVar5) {
    *pcVar2 = '\0';
  }
  strcat(local_27,"TEA");
  local_10 = strlen(local_27);
  memcpy(local_27 + local_10,this->m_apKey,(this->super_IMethod).m_keylength);
  sprintf(local_27 + (this->super_IMethod).m_keylength + local_10,"%d%d",
          (this->super_IMethod).m_iMode,(this->super_IMethod).m_iPadding);
  CSHA::CSHA(&local_94);
  iDataLength = strlen(local_27);
  CSHA::AddData(&local_94,local_27,iDataLength);
  CSHA::FinalDigest(&local_94,pcSig);
  return;
}

// Address: 0x80b351a
// Name: nsl::CTEA::EncryptBlock
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TEA.cpp:97
// Evidence: ev_c76f387f0c2077517af4a368bb7efba0289e8825250b1570791897366aaad4f5
/* DWARF original prototype: void EncryptBlock(CTEA * this, uchar * pucIn, uchar * pucOut) */

void __thiscall nsl::CTEA::EncryptBlock(CTEA *this,uchar *pucIn,uchar *pucOut)

{
  uint uVar1;
  bool bVar2;
  uint delta;
  uint n;
  uint local_24;
  uint local_20 [4];
  
                    /* Unresolved local var: uint[2] v@[???]
                       Unresolved local var: uint[2] w@[???]
                       Unresolved local var: uint y@[DW_OP_reg6(ESI)]
                       Unresolved local var: uint z@[DW_OP_reg3(EBX)]
                       Unresolved local var: uint sum@[DW_OP_reg7(EDI)] */
  IMethod::BytesToWord(pucIn,&local_24);
  IMethod::BytesToWord(pucIn + 4,local_20);
  uVar1 = 0;
  n = 0x20;
  while (bVar2 = n != 0, n = n - 1, bVar2) {
    local_24 = local_24 +
               (this->m_auiKey[uVar1 & 3] + uVar1 ^
               (local_20[0] >> 5 ^ local_20[0] << 4) + local_20[0]);
    uVar1 = uVar1 + 0x9e3779b9;
    local_20[0] = local_20[0] +
                  (this->m_auiKey[uVar1 >> 0xb & 3] + uVar1 ^
                  (local_24 >> 5 ^ local_24 * 0x10) + local_24);
  }
  IMethod::WordToBytes(local_24,pucOut);
  IMethod::WordToBytes(local_20[0],pucOut + 4);
  return;
}

// Address: 0x80b35fa
// Name: nsl::CTEA::DecryptBlock
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TEA.cpp:116
// Evidence: ev_b3ea2adee03dcf3995920085a99ff404530c092cd014ea9fc37c15f52514e59f
/* DWARF original prototype: void DecryptBlock(CTEA * this, uchar * pucIn, uchar * pucOut) */

void __thiscall nsl::CTEA::DecryptBlock(CTEA *this,uchar *pucIn,uchar *pucOut)

{
  uint uVar1;
  bool bVar2;
  uint delta;
  uint n;
  uint local_24;
  uint local_20 [4];
  
                    /* Unresolved local var: uint[2] v@[???]
                       Unresolved local var: uint[2] w@[???]
                       Unresolved local var: uint y@[DW_OP_reg6(ESI)]
                       Unresolved local var: uint z@[DW_OP_reg3(EBX)]
                       Unresolved local var: uint sum@[DW_OP_reg7(EDI)] */
  IMethod::BytesToWord(pucIn,&local_24);
  IMethod::BytesToWord(pucIn + 4,local_20);
  uVar1 = 0xc6ef3720;
  n = 0x20;
  while (bVar2 = n != 0, n = n - 1, bVar2) {
    local_20[0] = local_20[0] -
                  (this->m_auiKey[uVar1 >> 0xb & 3] + uVar1 ^
                  (local_24 >> 5 ^ local_24 << 4) + local_24);
    uVar1 = uVar1 + 0x61c88647;
    local_24 = local_24 -
               (this->m_auiKey[uVar1 & 3] + uVar1 ^
               (local_20[0] >> 5 ^ local_20[0] * 0x10) + local_20[0]);
  }
  IMethod::WordToBytes(local_24,pucOut);
  IMethod::WordToBytes(local_20[0],pucOut + 4);
  return;
}

// Address: 0x80b36da
// Name: nsl::CTEA::Encrypt
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TEA.cpp:134
// Evidence: ev_f0bea326e691d030271c474e75315c07fe44a658110f69ed8f59c2b06338c762
/* DWARF original prototype: int Encrypt(CTEA * this, char * in, char * result, size_t n) */

int __thiscall nsl::CTEA::Encrypt(CTEA *this,char *in,char *result,size_t n)

{
  int iVar1;
  uint local_18;
  uchar *local_14;
  uchar *local_10;
  
                    /* Unresolved local var: size_t i@[???]
                       Unresolved local var: char * pin@[???]
                       Unresolved local var: char * presult@[???] */
  if ((this->super_IMethod).m_bInit == true) {
    if ((n == 0) || (n % (uint)(this->super_IMethod).m_blockSize != 0)) {
      iVar1 = -1;
    }
    else {
      if ((this->super_IMethod).m_iMode == 1) {
        local_14 = (uchar *)in;
        local_10 = (uchar *)result;
        for (local_18 = 0; local_18 < n / (uint)(this->super_IMethod).m_blockSize;
            local_18 = local_18 + 1) {
          IMethod::Xor(&this->super_IMethod,this->m_apchain,(char *)local_14);
          EncryptBlock(this,(uchar *)this->m_apchain,local_10);
          memcpy(this->m_apchain,local_10,(this->super_IMethod).m_blockSize);
          local_14 = local_14 + (this->super_IMethod).m_blockSize;
          local_10 = local_10 + (this->super_IMethod).m_blockSize;
        }
      }
      else if ((this->super_IMethod).m_iMode == 2) {
        local_14 = (uchar *)in;
        local_10 = (uchar *)result;
        for (local_18 = 0; local_18 < n / (uint)(this->super_IMethod).m_blockSize;
            local_18 = local_18 + 1) {
          EncryptBlock(this,(uchar *)this->m_apchain,local_10);
          IMethod::Xor(&this->super_IMethod,(char *)local_10,(char *)local_14);
          memcpy(this->m_apchain,local_10,(this->super_IMethod).m_blockSize);
          local_14 = local_14 + (this->super_IMethod).m_blockSize;
          local_10 = local_10 + (this->super_IMethod).m_blockSize;
        }
      }
      else {
        local_14 = (uchar *)in;
        local_10 = (uchar *)result;
        for (local_18 = 0; local_18 < n / (uint)(this->super_IMethod).m_blockSize;
            local_18 = local_18 + 1) {
          EncryptBlock(this,local_14,local_10);
          local_14 = local_14 + (this->super_IMethod).m_blockSize;
          local_10 = local_10 + (this->super_IMethod).m_blockSize;
        }
      }
      iVar1 = 1;
    }
  }
  else {
    iVar1 = -1;
  }
  return iVar1;
}

// Address: 0x80b38f4
// Name: nsl::CTEA::Decrypt
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TEA.cpp:180
// Evidence: ev_4e4bf1d5b13afbd9950044cd62a1235859d86a70a76b3b2191a4b80c7fef4888
/* DWARF original prototype: int Decrypt(CTEA * this, char * in, char * result, size_t n) */

int __thiscall nsl::CTEA::Decrypt(CTEA *this,char *in,char *result,size_t n)

{
  int iVar1;
  uint local_18;
  uchar *local_14;
  uchar *local_10;
  
                    /* Unresolved local var: size_t i@[???]
                       Unresolved local var: char * pin@[???]
                       Unresolved local var: char * presult@[???] */
  if ((this->super_IMethod).m_bInit == true) {
    if ((n == 0) || (n % (uint)(this->super_IMethod).m_blockSize != 0)) {
      iVar1 = -1;
    }
    else {
      if ((this->super_IMethod).m_iMode == 1) {
        local_14 = (uchar *)in;
        local_10 = (uchar *)result;
        for (local_18 = 0; local_18 < n / (uint)(this->super_IMethod).m_blockSize;
            local_18 = local_18 + 1) {
          DecryptBlock(this,local_14,local_10);
          IMethod::Xor(&this->super_IMethod,(char *)local_10,this->m_apchain);
          memcpy(this->m_apchain,local_14,(this->super_IMethod).m_blockSize);
          local_14 = local_14 + (this->super_IMethod).m_blockSize;
          local_10 = local_10 + (this->super_IMethod).m_blockSize;
        }
      }
      else if ((this->super_IMethod).m_iMode == 2) {
        local_14 = (uchar *)in;
        local_10 = (uchar *)result;
        for (local_18 = 0; local_18 < n / (uint)(this->super_IMethod).m_blockSize;
            local_18 = local_18 + 1) {
          EncryptBlock(this,(uchar *)this->m_apchain,local_10);
          IMethod::Xor(&this->super_IMethod,(char *)local_10,(char *)local_14);
          memcpy(this->m_apchain,local_14,(this->super_IMethod).m_blockSize);
          local_14 = local_14 + (this->super_IMethod).m_blockSize;
          local_10 = local_10 + (this->super_IMethod).m_blockSize;
        }
      }
      else {
        local_14 = (uchar *)in;
        local_10 = (uchar *)result;
        for (local_18 = 0; local_18 < n / (uint)(this->super_IMethod).m_blockSize;
            local_18 = local_18 + 1) {
          DecryptBlock(this,local_14,local_10);
          local_14 = local_14 + (this->super_IMethod).m_blockSize;
          local_10 = local_10 + (this->super_IMethod).m_blockSize;
        }
      }
      iVar1 = 1;
    }
  }
  else {
    iVar1 = -1;
  }
  return iVar1;
}

// Address: 0x80b3b0a
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TEA.cpp:226
// Evidence: ev_d9ac7a50cb1efd90c03917c771a4daa67bda8bd5277995a92e04b41e5bea8a05
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
  }
  return;
}

// Address: 0x80b3b4a
// Name: _GLOBAL__I__ZN3nsl4CTEA9sm_chain0E
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/TEA.cpp:226
// Evidence: ev_f72ad537218e9ae19d8395f71c5cd1f27f66665773782a5ec2f87839652143a1
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl4CTEA9sm_chain0E(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

