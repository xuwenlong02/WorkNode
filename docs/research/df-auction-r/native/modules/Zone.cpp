/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x809347c
// Name: Zone::Zone
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/Zone.cpp:9
// Evidence: ev_af0fe0f78f1d1b4dcd97bcb2e461ace43f0909c7878299337dfe306479c251a8
/* DWARF original prototype: void Zone(Zone * this) */

void __thiscall Zone::Zone(Zone *this)

{
  GSArea *this_00;
  
  this_00 = operator_new(0x30);
                    /* try { // try from 080934a0 to 080934a4 has its CatchHandler @ 080934a7 */
  GSArea::GSArea(this_00,0);
  this->mArea[0] = &this_00->super_IArea;
  return;
}

// Address: 0x80934d0
// Name: Zone::~Zone
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/Zone.cpp:15
// Evidence: ev_b23b20bb4abe0dd7e5461be7b7f36a634d751a0c70c31abd81efe99524cfc645
/* DWARF original prototype: void ~Zone(Zone * this, int __in_chrg) */

void __thiscall Zone::~Zone(Zone *this,int __in_chrg)

{
  if (this->mArea[0] != (IArea *)0x0) {
    (*this->mArea[0]->_vptr_IArea[1])(this->mArea[0]);
  }
  return;
}

// Address: 0x80934f8
// Name: GSArea::GetSpareKey
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/Zone.cpp:22
// Evidence: ev_2814cfb42cfc43ded2e5745cd5aa6fa6611ff5bf7b7e4a2e45e167437992501b
/* DWARF original prototype: int GetSpareKey(GSArea * this) */

int __thiscall GSArea::GetSpareKey(GSArea *this)

{
  this->mSpareKey = this->mSpareKey + 1;
  return this->mSpareKey;
}

// Address: 0x8093512
// Name: GSArea::SetServiceRunning
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/Zone.cpp:30
// Evidence: ev_6f0da0c706a5ad953d52186052f1b7e797e46d117d7c554b24a71c2eaaf19e62
/* DWARF original prototype: void SetServiceRunning(GSArea * this, bool bServiceRunning) */

void __thiscall GSArea::SetServiceRunning(GSArea *this,bool bServiceRunning)

{
  this->mbServiceRunning = bServiceRunning;
  return;
}

// Address: 0x809352a
// Name: GSArea::IsServiceRunning
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/Zone.cpp:35
// Evidence: ev_95ad6285dc6c147f00b3c461fbceec6af96326ff2294c4dc43b8348e1d65bbeb
/* DWARF original prototype: bool IsServiceRunning(GSArea * this) */

bool __thiscall GSArea::IsServiceRunning(GSArea *this)

{
  return this->mbServiceRunning;
}

// Address: 0x8093536
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/Zone.cpp:37
// Evidence: ev_2c0989606b04fb539c8c16a73f15a531cdd2122435f6603d76d6aab7b8e13c48
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
    if (nsl::GlobalInstance<nsl::TraceLog>::sync == '\0') {
      nsl::GlobalInstance<nsl::TraceLog>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock
                (&nsl::GlobalInstance<nsl::TraceLog>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<nsl::TraceLog>::sync,&__dso_handle);
    }
    if (nsl::GlobalInstance<nsl::Script>::sync == '\0') {
      nsl::GlobalInstance<nsl::Script>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&nsl::GlobalInstance<nsl::Script>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<nsl::Script>::sync,&__dso_handle);
    }
    if (nsl::GlobalInstance<Zone>::sync == '\0') {
      nsl::GlobalInstance<Zone>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&nsl::GlobalInstance<Zone>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<Zone>::sync,&__dso_handle);
    }
  }
  return;
}

// Address: 0x8093635
// Name: _GLOBAL__I__ZN4ZoneC2Ev
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/Zone.cpp:37
// Evidence: ev_0a0a8d8faf943cfde12b27038a61bb8d4bda43ed66cf99afb3f84e41c87385d5
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN4ZoneC2Ev(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

