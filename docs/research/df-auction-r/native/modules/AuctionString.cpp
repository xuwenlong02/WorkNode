/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x8063210
// Name: initAuctionString
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionString.cpp:13
// Evidence: ev_b6d6c0cef430185ebe742a37d7d3b8c0777edf85c97c55f2e348fda09d805806
/* WARNING: Removing unreachable block (ram,0x08063852) */
/* WARNING: Removing unreachable block (ram,0x080638f4) */
/* WARNING: Removing unreachable block (ram,0x08063748) */
/* WARNING: Removing unreachable block (ram,0x080637ea) */
/* WARNING: Removing unreachable block (ram,0x0806363c) */
/* WARNING: Removing unreachable block (ram,0x080636df) */
/* WARNING: Removing unreachable block (ram,0x08063530) */
/* WARNING: Removing unreachable block (ram,0x080635d3) */
/* WARNING: Removing unreachable block (ram,0x08063424) */
/* WARNING: Removing unreachable block (ram,0x080634c7) */
/* WARNING: Removing unreachable block (ram,0x08063318) */
/* WARNING: Removing unreachable block (ram,0x080633bb) */
/* WARNING: Removing unreachable block (ram,0x0806339e) */
/* WARNING: Removing unreachable block (ram,0x08063441) */
/* WARNING: Removing unreachable block (ram,0x080634aa) */
/* WARNING: Removing unreachable block (ram,0x0806354d) */
/* WARNING: Removing unreachable block (ram,0x080635b6) */
/* WARNING: Removing unreachable block (ram,0x08063659) */
/* WARNING: Removing unreachable block (ram,0x080636c2) */
/* WARNING: Removing unreachable block (ram,0x08063765) */
/* WARNING: Removing unreachable block (ram,0x080637cd) */
/* WARNING: Removing unreachable block (ram,0x0806386f) */
/* WARNING: Removing unreachable block (ram,0x080638d7) */

bool initAuctionString(char *file)

{
  char *__src;
  undefined1 local_44 [7];
  allocator<char> local_3d;
  undefined1 local_3c [48];
  
                    /* Unresolved local var: bool result@[???] */
  if (file == (char *)0x0) {
    puts("Invalid file is null");
  }
  else {
    std::allocator<char>::allocator();
                    /* try { // try from 08063253 to 08063257 has its CatchHandler @ 0806328f */
    std::string::string(local_44,file,(allocator *)&local_3d);
                    /* try { // try from 08063266 to 0806326a has its CatchHandler @ 0806326d */
    np_server_xml::CServerXml::StrLoading(&g_ServerString_,(string)local_44);
                    /* try { // try from 08063288 to 0806328c has its CatchHandler @ 0806328f */
    std::string::~string(local_44);
    std::allocator<char>::~allocator(&local_3d);
    np_server_xml::CServerXml::getAuctionString((CServerXml *)local_3c,0x82cacc0,(bool *)0x0);
                    /* try { // try from 080632e4 to 080632e8 has its CatchHandler @ 0806331a */
    __src = (char *)std::string::c_str();
    strncpy(LETTER_TEXT[0],__src,0xff);
    std::string::~string(local_3c);
  }
  return false;
}

// Address: 0x8063909
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionString.cpp:98
// Evidence: ev_f00985edbad9998de23fa066c9eac55d325457db839f9ed28fa3e44a21c88ca4
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
  }
  return;
}

// Address: 0x8063949
// Name: _GLOBAL__I_LETTER_TEXT
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/AuctionString.cpp:98
// Evidence: ev_b88bb0426983fef1adf37e22af281f339ca009beb3a4469747744b497fbd47f9
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I_LETTER_TEXT(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

