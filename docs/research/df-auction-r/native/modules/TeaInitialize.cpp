/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80924e8
// Name: HandlerFor_DB_::TeaInitialize
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/TeaInitialize.cpp:11
// Evidence: ev_aba9fadb6e2202506fe2c59f5bfd28b8498c39f410c26d9c5dc54554509598c7
/* DWARF original prototype: void TeaInitialize(HandlerFor_DB_ * this) */

void __thiscall HandlerFor_DB_::TeaInitialize(HandlerFor_DB_ *this)

{
  TeaInitialize_taiwan(this);
  return;
}

// Address: 0x80924fc
// Name: HandlerFor_DB_::TeaInitialize_kor
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/TeaInitialize.cpp:26
// Evidence: ev_bc5d94499f8b016bb6b40e37f30502d73439fef970093354c2b81e18cde349af
/* DWARF original prototype: void TeaInitialize_kor(HandlerFor_DB_ * this) */

void __thiscall HandlerFor_DB_::TeaInitialize_kor(HandlerFor_DB_ *this)

{
  nsl::CTEA::Initialize(&this->mTEA,"qortmddkqortmdcksqordudwlswjdguswn",0x21,"",0,0);
  return;
}

// Address: 0x809253c
// Name: HandlerFor_DB_::TeaInitialize_jpn
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/TeaInitialize.cpp:36
// Evidence: ev_cdcdf9b4076ab72293c29630fb13000ac7990ff52e20ad735e973e2fe763dc20
/* DWARF original prototype: void TeaInitialize_jpn(HandlerFor_DB_ * this) */

void __thiscall HandlerFor_DB_::TeaInitialize_jpn(HandlerFor_DB_ *this)

{
  nsl::CTEA::Initialize(&this->mTEA,"qortmddkqortmdcksqordudwlswjdguswn",0x21,"",0,0);
  return;
}

// Address: 0x809257c
// Name: HandlerFor_DB_::TeaInitialize_china
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/TeaInitialize.cpp:45
// Evidence: ev_f59af542b79e35a213e4da883281d50b4a70d09157056d6fdc78a63e6b7adc27
/* DWARF original prototype: void TeaInitialize_china(HandlerFor_DB_ * this) */

void __thiscall HandlerFor_DB_::TeaInitialize_china(HandlerFor_DB_ *this)

{
  nsl::CTEA::Initialize(&this->mTEA,"Service Management Framework bySCM",0x21,"",0,0);
  return;
}

// Address: 0x80925bc
// Name: HandlerFor_DB_::TeaInitialize_taiwan
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/TeaInitialize.cpp:50
// Evidence: ev_72a9e424393cd90d51c2311cf67f336b6ae137eea1ae0f8ead3e51046f9c88d9
/* DWARF original prototype: void TeaInitialize_taiwan(HandlerFor_DB_ * this) */

void __thiscall HandlerFor_DB_::TeaInitialize_taiwan(HandlerFor_DB_ *this)

{
  nsl::CTEA::Initialize(&this->mTEA,"qortmddkqortmdcksqordudwlswjdguswn",0x21,"",0,0);
  return;
}

// Address: 0x80925fc
// Name: HandlerFor_DB_::TeaInitialize_usa
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/TeaInitialize.cpp:59
// Evidence: ev_3aeac8ec04779fed3e44895f54b08bfef33915923414ffa4d11f75b5930894a3
/* DWARF original prototype: void TeaInitialize_usa(HandlerFor_DB_ * this) */

void __thiscall HandlerFor_DB_::TeaInitialize_usa(HandlerFor_DB_ *this)

{
  nsl::CTEA::Initialize(&this->mTEA,"qortmddkqortmdcksqordudwlswjdguswn",0x21,"",0,0);
  return;
}

// Address: 0x809263c
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/TeaInitialize.cpp:73
// Evidence: ev_93db97bfbbb5c8845e987a5110d8fb5531438e2de7842bed14612e6af55c0357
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
  }
  return;
}

// Address: 0x80926fe
// Name: _GLOBAL__I__ZN14HandlerFor_DB_13TeaInitializeEv
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/auction_source/TeaInitialize.cpp:73
// Evidence: ev_4ea51a57d3e3af767d230fb8e484706cf255b9ebb47f160602ed2519e228328c
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN14HandlerFor_DB_13TeaInitializeEv(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

