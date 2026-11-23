/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x809271c
// Name: CSourceVersionMgr::CSourceVersionMgr
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/version.cpp:6
// Evidence: ev_1784147ffa8f800f0ed62415c9a333eaa1a5f0c1c8773b35977fdafbe6f1e21e
/* DWARF original prototype: void CSourceVersionMgr(CSourceVersionMgr * this) */

void __thiscall CSourceVersionMgr::CSourceVersionMgr(CSourceVersionMgr *this)

{
  std::vector<CSourceVersionMgr::SourceVersion,_std::allocator<CSourceVersionMgr::SourceVersion>_>::
  vector(&this->source_version_list_);
                    /* try { // try from 08092745 to 08092749 has its CatchHandler @ 0809274c */
  InsertSourceVersion(this,".svn/all-wcprops",0x850);
  return;
}

// Address: 0x809276e
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/version.cpp:9
// Evidence: ev_32df146777ca7d4d695c7ae0483387046f92cb9182bac120696d503ce65c8d62
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    CVersionMgr::CVersionMgr(&SERVER_VERSION,0,4,0xc,0xd);
    CSourceVersionMgr::CSourceVersionMgr(&g_SourceVersionMgr);
    __cxa_atexit(CSourceVersionMgr::~CSourceVersionMgr,&g_SourceVersionMgr,&__dso_handle);
  }
  return;
}

// Address: 0x80927da
// Name: _GLOBAL__I_SERVER_VERSION
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/version.cpp:9
// Evidence: ev_3a25fbe0626935a83a8c0df4e9cbbaa7d49373ddc8d29cd6f176d4106fd27f74
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I_SERVER_VERSION(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

