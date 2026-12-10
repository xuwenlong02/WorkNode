/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80bab04
// Name: nsl::CSHA::CSHA
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/SHA.cpp:28
// Evidence: ev_6c06cc70a7d47a68ddd2a65b06d93810044a95f09be3c6995ac853f8b835c5cb
/* DWARF original prototype: void CSHA(CSHA * this) */

void __thiscall nsl::CSHA::CSHA(CSHA *this)

{
  int local_8;
  
                    /* Unresolved local var: int i@[???] */
  for (local_8 = 0; local_8 < 8; local_8 = local_8 + 1) {
    this->m_auiBuf[local_8] = sm_H256[local_8];
  }
  this->m_auiBits[0] = 0;
  this->m_auiBits[1] = 0;
  return;
}

// Address: 0x80bab4c
// Name: nsl::CSHA::AddData
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/SHA.cpp:38
// Evidence: ev_a53ca32c76fcc38a4ee8f1fcb625f4fee32ba230f4a0b04e6eb57e686fd1146e
/* DWARF original prototype: void AddData(CSHA * this, char * pcData, int iDataLength) */

void __thiscall nsl::CSHA::AddData(CSHA *this,char *pcData,int iDataLength)

{
  CCryptorException *this_00;
  uint uVar1;
  size_t __n;
  
                    /* Unresolved local var: uint uiT@[???] */
  if (iDataLength < 1) {
    this_00 = (CCryptorException *)__cxa_allocate_exception(0xc);
                    /* try { // try from 080bab86 to 080bab8a has its CatchHandler @ 080bab8d */
    CCryptorException::CCryptorException
              (this_00,"AddData",0x28,
               "FileCrypt ERROR: in CSHA::AddData(), Data Length should be > 0!");
                    /* WARNING: Subroutine does not return */
    __cxa_throw(this_00,&CCryptorException::typeinfo,CCryptorException::~CCryptorException);
  }
  uVar1 = this->m_auiBits[0];
  this->m_auiBits[0] = iDataLength * 8 + uVar1;
  if (this->m_auiBits[0] < uVar1) {
    this->m_auiBits[1] = this->m_auiBits[1] + 1;
  }
  this->m_auiBits[1] = this->m_auiBits[1] + (iDataLength >> 0x1d);
  uVar1 = uVar1 >> 3 & 0x3f;
  if (uVar1 != 0) {
                    /* Unresolved local var: uchar * puc@[???] */
    __n = 0x40 - uVar1;
    memcpy(this->m_aucIn + uVar1,pcData,__n);
    Transform(this);
    pcData = pcData + __n;
    iDataLength = iDataLength - __n;
  }
  for (; 0x3f < iDataLength; iDataLength = iDataLength + -0x40) {
    memcpy(this->m_aucIn,pcData,0x40);
    Transform(this);
    pcData = pcData + 0x40;
  }
  memcpy(this->m_aucIn,pcData,iDataLength);
  this->m_bAddData = true;
  return;
}

// Address: 0x80bacce
// Name: nsl::CSHA::FinalDigest
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/SHA.cpp:81
// Evidence: ev_22eb5ef7eb7cb816743b474d21fbb6e8df9f48d1e52a5993106a19fd98f2dac5
/* DWARF original prototype: void FinalDigest(CSHA * this, char * pcDigest) */

void __thiscall nsl::CSHA::FinalDigest(CSHA *this,char *pcDigest)

{
  int iVar1;
  CCryptorException *this_00;
  uint uVar2;
  uchar *puVar3;
  int local_20;
  
                    /* Unresolved local var: uint uiCount@[???]
                       Unresolved local var: uchar * puc@[???] */
  if (this->m_bAddData != true) {
    this_00 = (CCryptorException *)__cxa_allocate_exception(0xc);
                    /* try { // try from 080bad10 to 080bad14 has its CatchHandler @ 080bad17 */
    CCryptorException::CCryptorException
              (this_00,"FinalDigest",0x54,
               "FileCrypt ERROR: in CSHA::FinalDigest(), No data Added before call!");
                    /* WARNING: Subroutine does not return */
    __cxa_throw(this_00,&CCryptorException::typeinfo,CCryptorException::~CCryptorException);
  }
  uVar2 = this->m_auiBits[0] >> 3 & 0x3f;
  puVar3 = this->m_aucIn + uVar2;
  *puVar3 = 0x80;
  iVar1 = -uVar2;
  uVar2 = iVar1 + 0x3f;
  if (uVar2 < 8) {
    memset(puVar3 + 1,0,uVar2);
    Transform(this);
    memset(this->m_aucIn,0,0x38);
  }
  else {
    memset(puVar3 + 1,0,iVar1 + 0x37);
  }
  Word2Bytes(this->m_auiBits + 1,this->m_aucIn + 0x38);
  Word2Bytes(this->m_auiBits,this->m_aucIn + 0x3c);
  Transform(this);
                    /* Unresolved local var: int i@[???] */
  for (local_20 = 0; local_20 < 8; local_20 = local_20 + 1) {
    Word2Bytes(this->m_auiBuf + local_20,(uchar *)pcDigest);
    pcDigest = pcDigest + 4;
  }
  Reset(this);
  return;
}

// Address: 0x80bae62
// Name: nsl::CSHA::Reset
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/SHA.cpp:121
// Evidence: ev_731d2a07c60e66c41d166ea407a96d9f38fb372b5be547d348d4fc4e2c1cedcc
/* DWARF original prototype: void Reset(CSHA * this) */

void __thiscall nsl::CSHA::Reset(CSHA *this)

{
  int local_8;
  
                    /* Unresolved local var: int i@[???] */
  for (local_8 = 0; local_8 < 8; local_8 = local_8 + 1) {
    this->m_auiBuf[local_8] = sm_H256[local_8];
  }
  this->m_auiBits[0] = 0;
  this->m_auiBits[1] = 0;
  this->m_bAddData = false;
  return;
}

// Address: 0x80baeb0
// Name: nsl::CSHA::Transform
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/SHA.cpp:133
// Evidence: ev_0ec60f3d5a67470179a01da45787a13259e9e35a9f3e697031cb898b56d0ae0d
/* DWARF original prototype: void Transform(CSHA * this) */

void __thiscall nsl::CSHA::Transform(CSHA *this)

{
  uint uVar1;
  uint uVar2;
  uint uVar3;
  int iVar4;
  uint local_138 [4];
  int local_128;
  int local_124;
  int local_120;
  int local_11c;
  int local_118;
  int local_114;
  int local_110;
  int local_10c;
  int local_108;
  int local_104;
  int local_100;
  int local_fc;
  int local_f8;
  int local_f4;
  int local_f0;
  int local_ec;
  int local_e8;
  int local_e4;
  int local_e0;
  int local_dc;
  int local_d8;
  int local_d4;
  int local_d0;
  int local_cc;
  int local_c8;
  int local_c4;
  int local_c0;
  int local_bc;
  int local_b8;
  int local_b4;
  int local_b0;
  int local_ac;
  int local_a8;
  int local_a4;
  int local_a0;
  int local_9c;
  int local_98;
  int local_94;
  int local_90;
  int local_8c;
  int local_88;
  int local_84;
  int local_80;
  int local_7c;
  int local_78;
  int local_74;
  int local_70;
  int local_6c;
  int local_68;
  int local_64;
  int local_60;
  int local_5c;
  int local_58;
  int local_54;
  int local_50;
  int local_4c;
  int local_48;
  int local_44;
  int local_40;
  int local_3c;
  uchar *local_38;
  int local_34;
  uint local_30;
  uint local_2c;
  uint local_28;
  uint local_24;
  uint local_20;
  uint local_1c;
  uint local_18;
  uint local_14;
  int local_10;
  
                    /* Unresolved local var: uchar * pucIn@[???]
                       Unresolved local var: uint[64] auiW@[???]
                       Unresolved local var: int i@[???]
                       Unresolved local var: uint a@[???]
                       Unresolved local var: uint b@[???]
                       Unresolved local var: uint c@[???]
                       Unresolved local var: uint d@[???]
                       Unresolved local var: uint e@[???]
                       Unresolved local var: uint f@[???]
                       Unresolved local var: uint g@[???]
                       Unresolved local var: uint h@[???]
                       Unresolved local var: uint t@[???] */
  local_38 = this->m_aucIn;
  for (local_34 = 0; local_34 < 0x10; local_34 = local_34 + 1) {
    Bytes2Word(local_38,local_138 + local_34);
    local_38 = local_38 + 4;
  }
  for (local_34 = 0x10; iVar4 = local_34, local_34 < 0x40; local_34 = local_34 + 1) {
    uVar1 = sig1(local_138[local_34 + -2]);
    uVar3 = local_138[local_34 + -7];
    uVar2 = sig0(local_138[local_34 + -0xf]);
    local_138[iVar4] = uVar1 + uVar3 + uVar2 + local_138[local_34 + -0x10];
  }
  local_30 = this->m_auiBuf[0];
  local_2c = this->m_auiBuf[1];
  local_28 = this->m_auiBuf[2];
  local_24 = this->m_auiBuf[3];
  local_20 = this->m_auiBuf[4];
  local_1c = this->m_auiBuf[5];
  local_18 = this->m_auiBuf[6];
  local_14 = this->m_auiBuf[7];
  uVar3 = SIG1(local_20);
  iVar4 = uVar3 + local_14;
  uVar3 = CH(local_20,local_1c,local_18);
  local_10 = iVar4 + uVar3 + 0x428a2f98 + local_138[0];
  uVar3 = SIG0(local_30);
  iVar4 = uVar3 + local_10;
  local_14 = MAJ(local_30,local_2c,local_28);
  local_14 = iVar4 + local_14;
  local_24 = local_24 + local_10;
  uVar3 = SIG1(local_24);
  iVar4 = uVar3 + local_18;
  uVar3 = CH(local_24,local_20,local_1c);
  local_10 = iVar4 + uVar3 + 0x71374491 + local_138[1];
  uVar3 = SIG0(local_14);
  iVar4 = uVar3 + local_10;
  local_18 = MAJ(local_14,local_30,local_2c);
  local_18 = iVar4 + local_18;
  local_28 = local_28 + local_10;
  uVar3 = SIG1(local_28);
  iVar4 = uVar3 + local_1c;
  uVar3 = CH(local_28,local_24,local_20);
  local_10 = iVar4 + uVar3 + 0xb5c0fbcf + local_138[2];
  uVar3 = SIG0(local_18);
  iVar4 = uVar3 + local_10;
  local_1c = MAJ(local_18,local_14,local_30);
  local_1c = iVar4 + local_1c;
  local_2c = local_2c + local_10;
  uVar3 = SIG1(local_2c);
  iVar4 = uVar3 + local_20;
  uVar3 = CH(local_2c,local_28,local_24);
  local_10 = iVar4 + uVar3 + 0xe9b5dba5 + local_138[3];
  uVar3 = SIG0(local_1c);
  iVar4 = uVar3 + local_10;
  local_20 = MAJ(local_1c,local_18,local_14);
  local_20 = iVar4 + local_20;
  local_30 = local_30 + local_10;
  uVar3 = SIG1(local_30);
  iVar4 = uVar3 + local_24;
  uVar3 = CH(local_30,local_2c,local_28);
  local_10 = iVar4 + uVar3 + 0x3956c25b + local_128;
  uVar3 = SIG0(local_20);
  iVar4 = uVar3 + local_10;
  local_24 = MAJ(local_20,local_1c,local_18);
  local_24 = iVar4 + local_24;
  local_14 = local_14 + local_10;
  uVar3 = SIG1(local_14);
  iVar4 = uVar3 + local_28;
  uVar3 = CH(local_14,local_30,local_2c);
  local_10 = iVar4 + uVar3 + 0x59f111f1 + local_124;
  uVar3 = SIG0(local_24);
  iVar4 = uVar3 + local_10;
  local_28 = MAJ(local_24,local_20,local_1c);
  local_28 = iVar4 + local_28;
  local_18 = local_18 + local_10;
  uVar3 = SIG1(local_18);
  iVar4 = uVar3 + local_2c;
  uVar3 = CH(local_18,local_14,local_30);
  local_10 = iVar4 + uVar3 + 0x923f82a4 + local_120;
  uVar3 = SIG0(local_28);
  iVar4 = uVar3 + local_10;
  local_2c = MAJ(local_28,local_24,local_20);
  local_2c = iVar4 + local_2c;
  local_1c = local_1c + local_10;
  uVar3 = SIG1(local_1c);
  iVar4 = uVar3 + local_30;
  uVar3 = CH(local_1c,local_18,local_14);
  local_10 = iVar4 + uVar3 + 0xab1c5ed5 + local_11c;
  uVar3 = SIG0(local_2c);
  iVar4 = uVar3 + local_10;
  local_30 = MAJ(local_2c,local_28,local_24);
  local_30 = iVar4 + local_30;
  local_20 = local_20 + local_10;
  uVar3 = SIG1(local_20);
  iVar4 = uVar3 + local_14;
  uVar3 = CH(local_20,local_1c,local_18);
  local_10 = iVar4 + uVar3 + 0xd807aa98 + local_118;
  uVar3 = SIG0(local_30);
  iVar4 = uVar3 + local_10;
  local_14 = MAJ(local_30,local_2c,local_28);
  local_14 = iVar4 + local_14;
  local_24 = local_24 + local_10;
  uVar3 = SIG1(local_24);
  iVar4 = uVar3 + local_18;
  uVar3 = CH(local_24,local_20,local_1c);
  local_10 = iVar4 + uVar3 + 0x12835b01 + local_114;
  uVar3 = SIG0(local_14);
  iVar4 = uVar3 + local_10;
  local_18 = MAJ(local_14,local_30,local_2c);
  local_18 = iVar4 + local_18;
  local_28 = local_28 + local_10;
  uVar3 = SIG1(local_28);
  iVar4 = uVar3 + local_1c;
  uVar3 = CH(local_28,local_24,local_20);
  local_10 = iVar4 + uVar3 + 0x243185be + local_110;
  uVar3 = SIG0(local_18);
  iVar4 = uVar3 + local_10;
  local_1c = MAJ(local_18,local_14,local_30);
  local_1c = iVar4 + local_1c;
  local_2c = local_2c + local_10;
  uVar3 = SIG1(local_2c);
  iVar4 = uVar3 + local_20;
  uVar3 = CH(local_2c,local_28,local_24);
  local_10 = iVar4 + uVar3 + 0x550c7dc3 + local_10c;
  uVar3 = SIG0(local_1c);
  iVar4 = uVar3 + local_10;
  local_20 = MAJ(local_1c,local_18,local_14);
  local_20 = iVar4 + local_20;
  local_30 = local_30 + local_10;
  uVar3 = SIG1(local_30);
  iVar4 = uVar3 + local_24;
  uVar3 = CH(local_30,local_2c,local_28);
  local_10 = iVar4 + uVar3 + 0x72be5d74 + local_108;
  uVar3 = SIG0(local_20);
  iVar4 = uVar3 + local_10;
  local_24 = MAJ(local_20,local_1c,local_18);
  local_24 = iVar4 + local_24;
  local_14 = local_14 + local_10;
  uVar3 = SIG1(local_14);
  iVar4 = uVar3 + local_28;
  uVar3 = CH(local_14,local_30,local_2c);
  local_10 = iVar4 + uVar3 + 0x80deb1fe + local_104;
  uVar3 = SIG0(local_24);
  iVar4 = uVar3 + local_10;
  local_28 = MAJ(local_24,local_20,local_1c);
  local_28 = iVar4 + local_28;
  local_18 = local_18 + local_10;
  uVar3 = SIG1(local_18);
  iVar4 = uVar3 + local_2c;
  uVar3 = CH(local_18,local_14,local_30);
  local_10 = iVar4 + uVar3 + 0x9bdc06a7 + local_100;
  uVar3 = SIG0(local_28);
  iVar4 = uVar3 + local_10;
  local_2c = MAJ(local_28,local_24,local_20);
  local_2c = iVar4 + local_2c;
  local_1c = local_1c + local_10;
  uVar3 = SIG1(local_1c);
  iVar4 = uVar3 + local_30;
  uVar3 = CH(local_1c,local_18,local_14);
  local_10 = iVar4 + uVar3 + 0xc19bf174 + local_fc;
  uVar3 = SIG0(local_2c);
  iVar4 = uVar3 + local_10;
  local_30 = MAJ(local_2c,local_28,local_24);
  local_30 = iVar4 + local_30;
  local_20 = local_20 + local_10;
  uVar3 = SIG1(local_20);
  iVar4 = uVar3 + local_14;
  uVar3 = CH(local_20,local_1c,local_18);
  local_10 = iVar4 + uVar3 + 0xe49b69c1 + local_f8;
  uVar3 = SIG0(local_30);
  iVar4 = uVar3 + local_10;
  local_14 = MAJ(local_30,local_2c,local_28);
  local_14 = iVar4 + local_14;
  local_24 = local_24 + local_10;
  uVar3 = SIG1(local_24);
  iVar4 = uVar3 + local_18;
  uVar3 = CH(local_24,local_20,local_1c);
  local_10 = iVar4 + uVar3 + 0xefbe4786 + local_f4;
  uVar3 = SIG0(local_14);
  iVar4 = uVar3 + local_10;
  local_18 = MAJ(local_14,local_30,local_2c);
  local_18 = iVar4 + local_18;
  local_28 = local_28 + local_10;
  uVar3 = SIG1(local_28);
  iVar4 = uVar3 + local_1c;
  uVar3 = CH(local_28,local_24,local_20);
  local_10 = iVar4 + uVar3 + 0xfc19dc6 + local_f0;
  uVar3 = SIG0(local_18);
  iVar4 = uVar3 + local_10;
  local_1c = MAJ(local_18,local_14,local_30);
  local_1c = iVar4 + local_1c;
  local_2c = local_2c + local_10;
  uVar3 = SIG1(local_2c);
  iVar4 = uVar3 + local_20;
  uVar3 = CH(local_2c,local_28,local_24);
  local_10 = iVar4 + uVar3 + 0x240ca1cc + local_ec;
  uVar3 = SIG0(local_1c);
  iVar4 = uVar3 + local_10;
  local_20 = MAJ(local_1c,local_18,local_14);
  local_20 = iVar4 + local_20;
  local_30 = local_30 + local_10;
  uVar3 = SIG1(local_30);
  iVar4 = uVar3 + local_24;
  uVar3 = CH(local_30,local_2c,local_28);
  local_10 = iVar4 + uVar3 + 0x2de92c6f + local_e8;
  uVar3 = SIG0(local_20);
  iVar4 = uVar3 + local_10;
  local_24 = MAJ(local_20,local_1c,local_18);
  local_24 = iVar4 + local_24;
  local_14 = local_14 + local_10;
  uVar3 = SIG1(local_14);
  iVar4 = uVar3 + local_28;
  uVar3 = CH(local_14,local_30,local_2c);
  local_10 = iVar4 + uVar3 + 0x4a7484aa + local_e4;
  uVar3 = SIG0(local_24);
  iVar4 = uVar3 + local_10;
  local_28 = MAJ(local_24,local_20,local_1c);
  local_28 = iVar4 + local_28;
  local_18 = local_18 + local_10;
  uVar3 = SIG1(local_18);
  iVar4 = uVar3 + local_2c;
  uVar3 = CH(local_18,local_14,local_30);
  local_10 = iVar4 + uVar3 + 0x5cb0a9dc + local_e0;
  uVar3 = SIG0(local_28);
  iVar4 = uVar3 + local_10;
  local_2c = MAJ(local_28,local_24,local_20);
  local_2c = iVar4 + local_2c;
  local_1c = local_1c + local_10;
  uVar3 = SIG1(local_1c);
  iVar4 = uVar3 + local_30;
  uVar3 = CH(local_1c,local_18,local_14);
  local_10 = iVar4 + uVar3 + 0x76f988da + local_dc;
  uVar3 = SIG0(local_2c);
  iVar4 = uVar3 + local_10;
  local_30 = MAJ(local_2c,local_28,local_24);
  local_30 = iVar4 + local_30;
  local_20 = local_20 + local_10;
  uVar3 = SIG1(local_20);
  iVar4 = uVar3 + local_14;
  uVar3 = CH(local_20,local_1c,local_18);
  local_10 = iVar4 + uVar3 + 0x983e5152 + local_d8;
  uVar3 = SIG0(local_30);
  iVar4 = uVar3 + local_10;
  local_14 = MAJ(local_30,local_2c,local_28);
  local_14 = iVar4 + local_14;
  local_24 = local_24 + local_10;
  uVar3 = SIG1(local_24);
  iVar4 = uVar3 + local_18;
  uVar3 = CH(local_24,local_20,local_1c);
  local_10 = iVar4 + uVar3 + 0xa831c66d + local_d4;
  uVar3 = SIG0(local_14);
  iVar4 = uVar3 + local_10;
  local_18 = MAJ(local_14,local_30,local_2c);
  local_18 = iVar4 + local_18;
  local_28 = local_28 + local_10;
  uVar3 = SIG1(local_28);
  iVar4 = uVar3 + local_1c;
  uVar3 = CH(local_28,local_24,local_20);
  local_10 = iVar4 + uVar3 + 0xb00327c8 + local_d0;
  uVar3 = SIG0(local_18);
  iVar4 = uVar3 + local_10;
  local_1c = MAJ(local_18,local_14,local_30);
  local_1c = iVar4 + local_1c;
  local_2c = local_2c + local_10;
  uVar3 = SIG1(local_2c);
  iVar4 = uVar3 + local_20;
  uVar3 = CH(local_2c,local_28,local_24);
  local_10 = iVar4 + uVar3 + 0xbf597fc7 + local_cc;
  uVar3 = SIG0(local_1c);
  iVar4 = uVar3 + local_10;
  local_20 = MAJ(local_1c,local_18,local_14);
  local_20 = iVar4 + local_20;
  local_30 = local_30 + local_10;
  uVar3 = SIG1(local_30);
  iVar4 = uVar3 + local_24;
  uVar3 = CH(local_30,local_2c,local_28);
  local_10 = iVar4 + uVar3 + 0xc6e00bf3 + local_c8;
  uVar3 = SIG0(local_20);
  iVar4 = uVar3 + local_10;
  local_24 = MAJ(local_20,local_1c,local_18);
  local_24 = iVar4 + local_24;
  local_14 = local_14 + local_10;
  uVar3 = SIG1(local_14);
  iVar4 = uVar3 + local_28;
  uVar3 = CH(local_14,local_30,local_2c);
  local_10 = iVar4 + uVar3 + 0xd5a79147 + local_c4;
  uVar3 = SIG0(local_24);
  iVar4 = uVar3 + local_10;
  local_28 = MAJ(local_24,local_20,local_1c);
  local_28 = iVar4 + local_28;
  local_18 = local_18 + local_10;
  uVar3 = SIG1(local_18);
  iVar4 = uVar3 + local_2c;
  uVar3 = CH(local_18,local_14,local_30);
  local_10 = iVar4 + uVar3 + 0x6ca6351 + local_c0;
  uVar3 = SIG0(local_28);
  iVar4 = uVar3 + local_10;
  local_2c = MAJ(local_28,local_24,local_20);
  local_2c = iVar4 + local_2c;
  local_1c = local_1c + local_10;
  uVar3 = SIG1(local_1c);
  iVar4 = uVar3 + local_30;
  uVar3 = CH(local_1c,local_18,local_14);
  local_10 = iVar4 + uVar3 + 0x14292967 + local_bc;
  uVar3 = SIG0(local_2c);
  iVar4 = uVar3 + local_10;
  local_30 = MAJ(local_2c,local_28,local_24);
  local_30 = iVar4 + local_30;
  local_20 = local_20 + local_10;
  uVar3 = SIG1(local_20);
  iVar4 = uVar3 + local_14;
  uVar3 = CH(local_20,local_1c,local_18);
  local_10 = iVar4 + uVar3 + 0x27b70a85 + local_b8;
  uVar3 = SIG0(local_30);
  iVar4 = uVar3 + local_10;
  local_14 = MAJ(local_30,local_2c,local_28);
  local_14 = iVar4 + local_14;
  local_24 = local_24 + local_10;
  uVar3 = SIG1(local_24);
  iVar4 = uVar3 + local_18;
  uVar3 = CH(local_24,local_20,local_1c);
  local_10 = iVar4 + uVar3 + 0x2e1b2138 + local_b4;
  uVar3 = SIG0(local_14);
  iVar4 = uVar3 + local_10;
  local_18 = MAJ(local_14,local_30,local_2c);
  local_18 = iVar4 + local_18;
  local_28 = local_28 + local_10;
  uVar3 = SIG1(local_28);
  iVar4 = uVar3 + local_1c;
  uVar3 = CH(local_28,local_24,local_20);
  local_10 = iVar4 + uVar3 + 0x4d2c6dfc + local_b0;
  uVar3 = SIG0(local_18);
  iVar4 = uVar3 + local_10;
  local_1c = MAJ(local_18,local_14,local_30);
  local_1c = iVar4 + local_1c;
  local_2c = local_2c + local_10;
  uVar3 = SIG1(local_2c);
  iVar4 = uVar3 + local_20;
  uVar3 = CH(local_2c,local_28,local_24);
  local_10 = iVar4 + uVar3 + 0x53380d13 + local_ac;
  uVar3 = SIG0(local_1c);
  iVar4 = uVar3 + local_10;
  local_20 = MAJ(local_1c,local_18,local_14);
  local_20 = iVar4 + local_20;
  local_30 = local_30 + local_10;
  uVar3 = SIG1(local_30);
  iVar4 = uVar3 + local_24;
  uVar3 = CH(local_30,local_2c,local_28);
  local_10 = iVar4 + uVar3 + 0x650a7354 + local_a8;
  uVar3 = SIG0(local_20);
  iVar4 = uVar3 + local_10;
  local_24 = MAJ(local_20,local_1c,local_18);
  local_24 = iVar4 + local_24;
  local_14 = local_14 + local_10;
  uVar3 = SIG1(local_14);
  iVar4 = uVar3 + local_28;
  uVar3 = CH(local_14,local_30,local_2c);
  local_10 = iVar4 + uVar3 + 0x766a0abb + local_a4;
  uVar3 = SIG0(local_24);
  iVar4 = uVar3 + local_10;
  local_28 = MAJ(local_24,local_20,local_1c);
  local_28 = iVar4 + local_28;
  local_18 = local_18 + local_10;
  uVar3 = SIG1(local_18);
  iVar4 = uVar3 + local_2c;
  uVar3 = CH(local_18,local_14,local_30);
  local_10 = iVar4 + uVar3 + 0x81c2c92e + local_a0;
  uVar3 = SIG0(local_28);
  iVar4 = uVar3 + local_10;
  local_2c = MAJ(local_28,local_24,local_20);
  local_2c = iVar4 + local_2c;
  local_1c = local_1c + local_10;
  uVar3 = SIG1(local_1c);
  iVar4 = uVar3 + local_30;
  uVar3 = CH(local_1c,local_18,local_14);
  local_10 = iVar4 + uVar3 + 0x92722c85 + local_9c;
  uVar3 = SIG0(local_2c);
  iVar4 = uVar3 + local_10;
  local_30 = MAJ(local_2c,local_28,local_24);
  local_30 = iVar4 + local_30;
  local_20 = local_20 + local_10;
  uVar3 = SIG1(local_20);
  iVar4 = uVar3 + local_14;
  uVar3 = CH(local_20,local_1c,local_18);
  local_10 = iVar4 + uVar3 + 0xa2bfe8a1 + local_98;
  uVar3 = SIG0(local_30);
  iVar4 = uVar3 + local_10;
  local_14 = MAJ(local_30,local_2c,local_28);
  local_14 = iVar4 + local_14;
  local_24 = local_24 + local_10;
  uVar3 = SIG1(local_24);
  iVar4 = uVar3 + local_18;
  uVar3 = CH(local_24,local_20,local_1c);
  local_10 = iVar4 + uVar3 + 0xa81a664b + local_94;
  uVar3 = SIG0(local_14);
  iVar4 = uVar3 + local_10;
  local_18 = MAJ(local_14,local_30,local_2c);
  local_18 = iVar4 + local_18;
  local_28 = local_28 + local_10;
  uVar3 = SIG1(local_28);
  iVar4 = uVar3 + local_1c;
  uVar3 = CH(local_28,local_24,local_20);
  local_10 = iVar4 + uVar3 + 0xc24b8b70 + local_90;
  uVar3 = SIG0(local_18);
  iVar4 = uVar3 + local_10;
  local_1c = MAJ(local_18,local_14,local_30);
  local_1c = iVar4 + local_1c;
  local_2c = local_2c + local_10;
  uVar3 = SIG1(local_2c);
  iVar4 = uVar3 + local_20;
  uVar3 = CH(local_2c,local_28,local_24);
  local_10 = iVar4 + uVar3 + 0xc76c51a3 + local_8c;
  uVar3 = SIG0(local_1c);
  iVar4 = uVar3 + local_10;
  local_20 = MAJ(local_1c,local_18,local_14);
  local_20 = iVar4 + local_20;
  local_30 = local_30 + local_10;
  uVar3 = SIG1(local_30);
  iVar4 = uVar3 + local_24;
  uVar3 = CH(local_30,local_2c,local_28);
  local_10 = iVar4 + uVar3 + 0xd192e819 + local_88;
  uVar3 = SIG0(local_20);
  iVar4 = uVar3 + local_10;
  local_24 = MAJ(local_20,local_1c,local_18);
  local_24 = iVar4 + local_24;
  local_14 = local_14 + local_10;
  uVar3 = SIG1(local_14);
  iVar4 = uVar3 + local_28;
  uVar3 = CH(local_14,local_30,local_2c);
  local_10 = iVar4 + uVar3 + 0xd6990624 + local_84;
  uVar3 = SIG0(local_24);
  iVar4 = uVar3 + local_10;
  local_28 = MAJ(local_24,local_20,local_1c);
  local_28 = iVar4 + local_28;
  local_18 = local_18 + local_10;
  uVar3 = SIG1(local_18);
  iVar4 = uVar3 + local_2c;
  uVar3 = CH(local_18,local_14,local_30);
  local_10 = iVar4 + uVar3 + 0xf40e3585 + local_80;
  uVar3 = SIG0(local_28);
  iVar4 = uVar3 + local_10;
  local_2c = MAJ(local_28,local_24,local_20);
  local_2c = iVar4 + local_2c;
  local_1c = local_1c + local_10;
  uVar3 = SIG1(local_1c);
  iVar4 = uVar3 + local_30;
  uVar3 = CH(local_1c,local_18,local_14);
  local_10 = iVar4 + uVar3 + 0x106aa070 + local_7c;
  uVar3 = SIG0(local_2c);
  iVar4 = uVar3 + local_10;
  local_30 = MAJ(local_2c,local_28,local_24);
  local_30 = iVar4 + local_30;
  local_20 = local_20 + local_10;
  uVar3 = SIG1(local_20);
  iVar4 = uVar3 + local_14;
  uVar3 = CH(local_20,local_1c,local_18);
  local_10 = iVar4 + uVar3 + 0x19a4c116 + local_78;
  uVar3 = SIG0(local_30);
  iVar4 = uVar3 + local_10;
  local_14 = MAJ(local_30,local_2c,local_28);
  local_14 = iVar4 + local_14;
  local_24 = local_24 + local_10;
  uVar3 = SIG1(local_24);
  iVar4 = uVar3 + local_18;
  uVar3 = CH(local_24,local_20,local_1c);
  local_10 = iVar4 + uVar3 + 0x1e376c08 + local_74;
  uVar3 = SIG0(local_14);
  iVar4 = uVar3 + local_10;
  local_18 = MAJ(local_14,local_30,local_2c);
  local_18 = iVar4 + local_18;
  local_28 = local_28 + local_10;
  uVar3 = SIG1(local_28);
  iVar4 = uVar3 + local_1c;
  uVar3 = CH(local_28,local_24,local_20);
  local_10 = iVar4 + uVar3 + 0x2748774c + local_70;
  uVar3 = SIG0(local_18);
  iVar4 = uVar3 + local_10;
  local_1c = MAJ(local_18,local_14,local_30);
  local_1c = iVar4 + local_1c;
  local_2c = local_2c + local_10;
  uVar3 = SIG1(local_2c);
  iVar4 = uVar3 + local_20;
  uVar3 = CH(local_2c,local_28,local_24);
  local_10 = iVar4 + uVar3 + 0x34b0bcb5 + local_6c;
  uVar3 = SIG0(local_1c);
  iVar4 = uVar3 + local_10;
  local_20 = MAJ(local_1c,local_18,local_14);
  local_20 = iVar4 + local_20;
  local_30 = local_30 + local_10;
  uVar3 = SIG1(local_30);
  iVar4 = uVar3 + local_24;
  uVar3 = CH(local_30,local_2c,local_28);
  local_10 = iVar4 + uVar3 + 0x391c0cb3 + local_68;
  uVar3 = SIG0(local_20);
  iVar4 = uVar3 + local_10;
  local_24 = MAJ(local_20,local_1c,local_18);
  local_24 = iVar4 + local_24;
  local_14 = local_14 + local_10;
  uVar3 = SIG1(local_14);
  iVar4 = uVar3 + local_28;
  uVar3 = CH(local_14,local_30,local_2c);
  local_10 = iVar4 + uVar3 + 0x4ed8aa4a + local_64;
  uVar3 = SIG0(local_24);
  iVar4 = uVar3 + local_10;
  local_28 = MAJ(local_24,local_20,local_1c);
  local_28 = iVar4 + local_28;
  local_18 = local_18 + local_10;
  uVar3 = SIG1(local_18);
  iVar4 = uVar3 + local_2c;
  uVar3 = CH(local_18,local_14,local_30);
  local_10 = iVar4 + uVar3 + 0x5b9cca4f + local_60;
  uVar3 = SIG0(local_28);
  iVar4 = uVar3 + local_10;
  local_2c = MAJ(local_28,local_24,local_20);
  local_2c = iVar4 + local_2c;
  local_1c = local_1c + local_10;
  uVar3 = SIG1(local_1c);
  iVar4 = uVar3 + local_30;
  uVar3 = CH(local_1c,local_18,local_14);
  local_10 = iVar4 + uVar3 + 0x682e6ff3 + local_5c;
  uVar3 = SIG0(local_2c);
  iVar4 = uVar3 + local_10;
  local_30 = MAJ(local_2c,local_28,local_24);
  local_30 = iVar4 + local_30;
  local_20 = local_20 + local_10;
  uVar3 = SIG1(local_20);
  iVar4 = uVar3 + local_14;
  uVar3 = CH(local_20,local_1c,local_18);
  local_10 = iVar4 + uVar3 + 0x748f82ee + local_58;
  uVar3 = SIG0(local_30);
  iVar4 = uVar3 + local_10;
  local_14 = MAJ(local_30,local_2c,local_28);
  local_14 = iVar4 + local_14;
  local_24 = local_24 + local_10;
  uVar3 = SIG1(local_24);
  iVar4 = uVar3 + local_18;
  uVar3 = CH(local_24,local_20,local_1c);
  local_10 = iVar4 + uVar3 + 0x78a5636f + local_54;
  uVar3 = SIG0(local_14);
  iVar4 = uVar3 + local_10;
  local_18 = MAJ(local_14,local_30,local_2c);
  local_18 = iVar4 + local_18;
  local_28 = local_28 + local_10;
  uVar3 = SIG1(local_28);
  iVar4 = uVar3 + local_1c;
  uVar3 = CH(local_28,local_24,local_20);
  local_10 = iVar4 + uVar3 + 0x84c87814 + local_50;
  uVar3 = SIG0(local_18);
  iVar4 = uVar3 + local_10;
  local_1c = MAJ(local_18,local_14,local_30);
  local_1c = iVar4 + local_1c;
  local_2c = local_2c + local_10;
  uVar3 = SIG1(local_2c);
  iVar4 = uVar3 + local_20;
  uVar3 = CH(local_2c,local_28,local_24);
  local_10 = iVar4 + uVar3 + 0x8cc70208 + local_4c;
  uVar3 = SIG0(local_1c);
  iVar4 = uVar3 + local_10;
  local_20 = MAJ(local_1c,local_18,local_14);
  local_20 = iVar4 + local_20;
  local_30 = local_30 + local_10;
  uVar3 = SIG1(local_30);
  iVar4 = uVar3 + local_24;
  uVar3 = CH(local_30,local_2c,local_28);
  local_10 = iVar4 + uVar3 + 0x90befffa + local_48;
  uVar3 = SIG0(local_20);
  iVar4 = uVar3 + local_10;
  local_24 = MAJ(local_20,local_1c,local_18);
  local_24 = iVar4 + local_24;
  local_14 = local_14 + local_10;
  uVar3 = SIG1(local_14);
  iVar4 = uVar3 + local_28;
  uVar3 = CH(local_14,local_30,local_2c);
  local_10 = iVar4 + uVar3 + 0xa4506ceb + local_44;
  uVar3 = SIG0(local_24);
  iVar4 = uVar3 + local_10;
  local_28 = MAJ(local_24,local_20,local_1c);
  local_28 = iVar4 + local_28;
  local_18 = local_18 + local_10;
  uVar3 = SIG1(local_18);
  iVar4 = uVar3 + local_2c;
  uVar3 = CH(local_18,local_14,local_30);
  local_10 = iVar4 + uVar3 + 0xbef9a3f7 + local_40;
  uVar3 = SIG0(local_28);
  iVar4 = uVar3 + local_10;
  local_2c = MAJ(local_28,local_24,local_20);
  local_2c = iVar4 + local_2c;
  local_1c = local_1c + local_10;
  uVar3 = SIG1(local_1c);
  iVar4 = uVar3 + local_30;
  uVar3 = CH(local_1c,local_18,local_14);
  local_10 = iVar4 + uVar3 + 0xc67178f2 + local_3c;
  uVar3 = SIG0(local_2c);
  iVar4 = uVar3 + local_10;
  uVar3 = MAJ(local_2c,local_28,local_24);
  this->m_auiBuf[0] = this->m_auiBuf[0] + iVar4 + uVar3;
  this->m_auiBuf[1] = this->m_auiBuf[1] + local_2c;
  this->m_auiBuf[2] = this->m_auiBuf[2] + local_28;
  this->m_auiBuf[3] = this->m_auiBuf[3] + local_24;
  this->m_auiBuf[4] = this->m_auiBuf[4] + local_20 + local_10;
  this->m_auiBuf[5] = this->m_auiBuf[5] + local_1c;
  this->m_auiBuf[6] = this->m_auiBuf[6] + local_18;
  this->m_auiBuf[7] = this->m_auiBuf[7] + local_14;
  return;
}

// Address: 0x80bcd0a
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/SHA.cpp:262
// Evidence: ev_ad70e5804a8cd99d48363a58dcf6b5f1c3a6ee5b41ed26c55352ff2b241de05f
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
  }
  return;
}

// Address: 0x80bcd4a
// Name: _GLOBAL__I__ZN3nsl4CSHA7sm_K256E
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/basic_source/SHA.cpp:262
// Evidence: ev_c12ad44d4fa2e4b596ddf71d5658eb16aec01e547cb32471218c7169d7ab6e3f
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl4CSHA7sm_K256E(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

