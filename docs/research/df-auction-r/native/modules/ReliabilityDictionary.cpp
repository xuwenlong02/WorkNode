/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x807e38c
// Name: ReliabilityDictionary::ReliabilityDictionary
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/ReliabilityDictionary.cpp:4
// Evidence: ev_52a138cde5e04bf4e84310b705b1cf16f888e4a00770944175d87e2f7b74642f
/* DWARF original prototype: void ReliabilityDictionary(ReliabilityDictionary * this) */

void __thiscall ReliabilityDictionary::ReliabilityDictionary(ReliabilityDictionary *this)

{
  this->_vptr_ReliabilityDictionary = (_func_int_varargs **)&PTR__ReliabilityDictionary_0815b650;
  return;
}

// Address: 0x807e39a
// Name: ReliabilityDictionary::~ReliabilityDictionary
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/ReliabilityDictionary.cpp:8
// Evidence: ev_aa190a948ae13c728605a3b02e1d4ad8a6cece1f23adb40fa6fd7da516e57e88
/* WARNING: Removing unreachable block (ram,0x0807e3b2) */
/* DWARF original prototype: void ~ReliabilityDictionary(ReliabilityDictionary * this, int
   __in_chrg) */

void __thiscall
ReliabilityDictionary::~ReliabilityDictionary(ReliabilityDictionary *this,int __in_chrg)

{
  this->_vptr_ReliabilityDictionary = (_func_int_varargs **)&PTR__ReliabilityDictionary_0815b650;
  return;
}

// Address: 0x807e3c0
// Name: ReliabilityDictionary::~ReliabilityDictionary
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/ReliabilityDictionary.cpp:8
// Evidence: ev_5bebe774c5717c228399af77cbd2ebb18350e913dc88e9cc069359a0d42d717d
/* DWARF original prototype: void ~ReliabilityDictionary(ReliabilityDictionary * this, int
   __in_chrg) */

void __thiscall
ReliabilityDictionary::~ReliabilityDictionary(ReliabilityDictionary *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  ~ReliabilityDictionary(this,in_stack_ffffffe8);
  operator_delete(this);
  return;
}

// Address: 0x807e3de
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/ReliabilityDictionary.cpp:10
// Evidence: ev_abdbdbb739fb8257147e662673033e11ab838a1ed41f0841c642e5cbcfb1e2df
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
  }
  return;
}

// Address: 0x807e41e
// Name: _GLOBAL__I__ZN21ReliabilityDictionaryC2Ev
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/ReliabilityDictionary.cpp:10
// Evidence: ev_14c6f67a55f21c789c904d5bc7e02b14de229cadcf30e3a7b9b6c5f91fb84b67
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN21ReliabilityDictionaryC2Ev(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

