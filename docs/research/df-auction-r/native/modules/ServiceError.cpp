/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x80939e0
// Name: SetAuctionServiceErrorStr
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/AppCommon/AuctionCommon/ServiceError.cpp:13
// Evidence: ev_60913af9b6f76b80d5f5e4c798fa1d964aee877a6b52c52ed56630fac0dd7e32
/* WARNING: Unknown calling convention -- yet parameter storage is locked */
/* WARNING: Enum "COMMON_ERROR_LIST": Some values do not have unique names */

void SetAuctionServiceErrorStr(void)

{
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  *pmVar1;
  undefined1 local_5bc [16];
  pair<AUCTION_ERROR_LIST,_char*> local_5ac;
  AUCTION_ERROR_LIST_conflict local_5a4;
  undefined1 local_5a0 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_590;
  AUCTION_ERROR_LIST_conflict local_588;
  undefined1 local_584 [16];
  pair<COMMON_ERROR_LIST,_char*> local_574;
  COMMON_ERROR_LIST local_56c;
  undefined1 local_568 [16];
  pair<COMMON_ERROR_LIST,_char*> local_558;
  COMMON_ERROR_LIST local_550;
  undefined1 local_54c [16];
  pair<AUCTION_ERROR_LIST,_char*> local_53c;
  AUCTION_ERROR_LIST_conflict local_534;
  undefined1 local_530 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_520;
  AUCTION_ERROR_LIST_conflict local_518;
  undefined1 local_514 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_504;
  AUCTION_ERROR_LIST_conflict local_4fc;
  undefined1 local_4f8 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_4e8;
  AUCTION_ERROR_LIST_conflict local_4e0;
  undefined1 local_4dc [16];
  pair<AUCTION_ERROR_LIST,_char*> local_4cc;
  AUCTION_ERROR_LIST_conflict local_4c4;
  undefined1 local_4c0 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_4b0;
  AUCTION_ERROR_LIST_conflict local_4a8;
  undefined1 local_4a4 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_494;
  AUCTION_ERROR_LIST_conflict local_48c;
  undefined1 local_488 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_478;
  AUCTION_ERROR_LIST_conflict local_470;
  undefined1 local_46c [16];
  pair<AUCTION_ERROR_LIST,_char*> local_45c;
  AUCTION_ERROR_LIST_conflict local_454;
  undefined1 local_450 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_440;
  AUCTION_ERROR_LIST_conflict local_438;
  undefined1 local_434 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_424;
  AUCTION_ERROR_LIST_conflict local_41c;
  undefined1 local_418 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_408;
  AUCTION_ERROR_LIST_conflict local_400;
  undefined1 local_3fc [16];
  pair<AUCTION_ERROR_LIST,_char*> local_3ec;
  AUCTION_ERROR_LIST_conflict local_3e4;
  undefined1 local_3e0 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_3d0;
  AUCTION_ERROR_LIST_conflict local_3c8;
  undefined1 local_3c4 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_3b4;
  AUCTION_ERROR_LIST_conflict local_3ac;
  undefined1 local_3a8 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_398;
  AUCTION_ERROR_LIST_conflict local_390;
  undefined1 local_38c [16];
  pair<AUCTION_ERROR_LIST,_char*> local_37c;
  AUCTION_ERROR_LIST_conflict local_374;
  undefined1 local_370 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_360;
  AUCTION_ERROR_LIST_conflict local_358;
  undefined1 local_354 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_344;
  AUCTION_ERROR_LIST_conflict local_33c;
  undefined1 local_338 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_328;
  AUCTION_ERROR_LIST_conflict local_320;
  undefined1 local_31c [16];
  pair<AUCTION_ERROR_LIST,_char*> local_30c;
  AUCTION_ERROR_LIST_conflict local_304;
  undefined1 local_300 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_2f0;
  AUCTION_ERROR_LIST_conflict local_2e8;
  undefined1 local_2e4 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_2d4;
  AUCTION_ERROR_LIST_conflict local_2cc;
  undefined1 local_2c8 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_2b8;
  AUCTION_ERROR_LIST_conflict local_2b0;
  undefined1 local_2ac [16];
  pair<AUCTION_ERROR_LIST,_char*> local_29c;
  AUCTION_ERROR_LIST_conflict local_294;
  undefined1 local_290 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_280;
  AUCTION_ERROR_LIST_conflict local_278;
  undefined1 local_274 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_264;
  AUCTION_ERROR_LIST_conflict local_25c;
  undefined1 local_258 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_248;
  AUCTION_ERROR_LIST_conflict local_240;
  undefined1 local_23c [16];
  pair<AUCTION_ERROR_LIST,_char*> local_22c;
  AUCTION_ERROR_LIST_conflict local_224;
  undefined1 local_220 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_210;
  AUCTION_ERROR_LIST_conflict local_208;
  undefined1 local_204 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_1f4;
  AUCTION_ERROR_LIST_conflict local_1ec;
  undefined1 local_1e8 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_1d8;
  AUCTION_ERROR_LIST_conflict local_1d0;
  undefined1 local_1cc [16];
  pair<AUCTION_ERROR_LIST,_char*> local_1bc;
  AUCTION_ERROR_LIST_conflict local_1b4;
  undefined1 local_1b0 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_1a0;
  AUCTION_ERROR_LIST_conflict local_198;
  undefined1 local_194 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_184;
  AUCTION_ERROR_LIST_conflict local_17c;
  undefined1 local_178 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_168;
  AUCTION_ERROR_LIST_conflict local_160;
  undefined1 local_15c [16];
  pair<AUCTION_ERROR_LIST,_char*> local_14c;
  AUCTION_ERROR_LIST_conflict local_144;
  undefined1 local_140 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_130;
  AUCTION_ERROR_LIST_conflict local_128;
  undefined1 local_124 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_114;
  AUCTION_ERROR_LIST_conflict local_10c;
  undefined1 local_108 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_f8;
  AUCTION_ERROR_LIST_conflict local_f0;
  undefined1 local_ec [16];
  pair<AUCTION_ERROR_LIST,_char*> local_dc;
  AUCTION_ERROR_LIST_conflict local_d4;
  undefined1 local_d0 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_c0;
  AUCTION_ERROR_LIST_conflict local_b8;
  undefined1 local_b4 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_a4;
  AUCTION_ERROR_LIST_conflict local_9c;
  undefined1 local_98 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_88;
  AUCTION_ERROR_LIST_conflict local_80;
  undefined1 local_7c [16];
  pair<AUCTION_ERROR_LIST,_char*> local_6c;
  AUCTION_ERROR_LIST_conflict local_64;
  undefined1 local_60 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_50;
  AUCTION_ERROR_LIST_conflict local_48;
  undefined1 local_44 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_34;
  AUCTION_ERROR_LIST_conflict local_2c;
  undefined1 local_28 [16];
  pair<AUCTION_ERROR_LIST,_char*> local_18;
  AUCTION_ERROR_LIST_conflict local_10;
  
  nsl::InitServiceErrorStr();
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",4,"ERROR_AUCTION_FAIL_ID_CREATE_");
  local_5a4 = ERROR_AUCTION_FAIL_ID_CREATE_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_5ac,&local_5a4,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_5bc + 8),&local_5ac);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08093a74 to 08093a78 has its CatchHandler @ 08093b15 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_5bc,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_5bc + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",5,"ERROR_AUCTION_CONNECTION_LOST_");
  local_588 = ERROR_AUCTION_CONNECTION_LOST_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_590,&local_588,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_5a0 + 8),&local_590);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08093b0e to 08093b12 has its CatchHandler @ 08093bcf */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_5a0,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_5a0 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",3,"ERROR_STOP_CALLED_");
  local_56c = ERROR_STOP_CALLED_;
  std::make_pair<COMMON_ERROR_LIST,_char_(&)[2048]>(&local_574,&local_56c,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<COMMON_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_584 + 8),&local_574);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08093bc8 to 08093bcc has its CatchHandler @ 08093c89 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_584,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_584 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",2,"ERROR_DB_CONNECTION_LOST");
  local_550 = ERROR_DB_CONNECTION_LOST;
  std::make_pair<COMMON_ERROR_LIST,_char_(&)[2048]>(&local_558,&local_550,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<COMMON_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_568 + 8),&local_558);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08093c82 to 08093c86 has its CatchHandler @ 08093d43 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_568,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_568 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",6,"ERROR_AUCTION_CONNECT_GA_FAIL_");
  local_534 = ERROR_AUCTION_CONNECT_GA_FAIL_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_53c,&local_534,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_54c + 8),&local_53c);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08093d3c to 08093d40 has its CatchHandler @ 08093dfd */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_54c,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_54c + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",7,"ERROR_AUCTION_REGIST_GA_FAIL_ID_DUPLICATE_");
  local_518 = ERROR_AUCTION_REGIST_GA_FAIL_ID_DUPLICATE_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_520,&local_518,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_530 + 8),&local_520);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08093df6 to 08093dfa has its CatchHandler @ 08093eb7 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_530,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_530 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",8,"ERROR_AUCTION_STOP_CALLED_");
  local_4fc = ERROR_AUCTION_STOP_CALLED_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_504,&local_4fc,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_514 + 8),&local_504);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08093eb0 to 08093eb4 has its CatchHandler @ 08093f71 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_514,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_514 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",9,"ERROR_AUCTION_FAIL_MEMORY_ALLOC_");
  local_4e0 = ERROR_AUCTION_FAIL_MEMORY_ALLOC_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_4e8,&local_4e0,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_4f8 + 8),&local_4e8);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08093f6a to 08093f6e has its CatchHandler @ 0809402b */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_4f8,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_4f8 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",10,"ERROR_AUCTION_FAIL_REGIST_ITEM_");
  local_4c4 = ERROR_AUCTION_FAIL_REGIST_ITEM_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_4cc,&local_4c4,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_4dc + 8),&local_4cc);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08094024 to 08094028 has its CatchHandler @ 080940e5 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_4dc,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_4dc + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0xb,"ERROR_AUCTION_FAIL_UNREGIST_ITEM_");
  local_4a8 = ERROR_AUCTION_FAIL_UNREGIST_ITEM_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_4b0,&local_4a8,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_4c0 + 8),&local_4b0);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 080940de to 080940e2 has its CatchHandler @ 0809419f */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_4c0,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_4c0 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0xc,"ERROR_AUCTION_FAIL_INSERT_CHARACTER_");
  local_48c = ERROR_AUCTION_FAIL_INSERT_CHARACTER_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_494,&local_48c,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_4a4 + 8),&local_494);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08094198 to 0809419c has its CatchHandler @ 08094259 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_4a4,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_4a4 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0xd,"ERROR_AUCTION_FAIL_INSERT_AVERAGE_PRICE_");
  local_470 = ERROR_AUCTION_FAIL_INSERT_AVERAGE_PRICE_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_478,&local_470,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_488 + 8),&local_478);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08094252 to 08094256 has its CatchHandler @ 08094313 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_488,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_488 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0xe,"ERROR_AUCTION_FAIL_INSERT_BY_ITEM_ID");
  local_454 = ERROR_AUCTION_FAIL_INSERT_BY_ITEM_ID;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_45c,&local_454,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_46c + 8),&local_45c);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 0809430c to 08094310 has its CatchHandler @ 080943cd */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_46c,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_46c + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0xf,
          "ERROR_AUCTION_FAIL_INSERT_BY_CATEGORY_RARITY_UPGRADE_LV");
  local_438 = ERROR_AUCTION_FAIL_INSERT_BY_CATEGORY_RARITY_UPGRADE_LV;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_440,&local_438,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_450 + 8),&local_440);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 080943c6 to 080943ca has its CatchHandler @ 08094487 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_450,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_450 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x10,
          "ERROR_AUCTION_FAIL_INSERT_BY_CATEGORY_RARITY_UPGRADE");
  local_41c = ERROR_AUCTION_FAIL_INSERT_BY_CATEGORY_RARITY_UPGRADE;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_424,&local_41c,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_434 + 8),&local_424);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08094480 to 08094484 has its CatchHandler @ 08094541 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_434,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_434 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x11,"ERROR_AUCTION_FAIL_INSERT_BY_CATEGORY_UPGRADE_LV");
  local_400 = ERROR_AUCTION_FAIL_INSERT_BY_CATEGORY_UPGRADE_LV;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_408,&local_400,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_418 + 8),&local_408);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 0809453a to 0809453e has its CatchHandler @ 080945fb */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_418,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_418 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x12,"ERROR_AUCTION_FAIL_INSERT_BY_CATEGORY_UPGRADE");
  local_3e4 = ERROR_AUCTION_FAIL_INSERT_BY_CATEGORY_UPGRADE;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_3ec,&local_3e4,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_3fc + 8),&local_3ec);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 080945f4 to 080945f8 has its CatchHandler @ 080946b5 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_3fc,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_3fc + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x13,
          "ERROR_CANNOT_FIND_AUCTION_DATA_TO_DELETE_FROM_SEARCH_MODULE");
  local_3c8 = ERROR_CANNOT_FIND_AUCTION_DATA_TO_DELETE_FROM_SEARCH_MODULE;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_3d0,&local_3c8,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_3e0 + 8),&local_3d0);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 080946ae to 080946b2 has its CatchHandler @ 0809476f */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_3e0,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_3e0 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x14,"ERROR_AUCTION_FAIL_SEARCH_BY_ITEM_ID");
  local_3ac = ERROR_AUCTION_FAIL_SEARCH_BY_ITEM_ID;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_3b4,&local_3ac,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_3c4 + 8),&local_3b4);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08094768 to 0809476c has its CatchHandler @ 08094829 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_3c4,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_3c4 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x15,
          "ERROR_AUCTION_FAIL_SEARCH_BY_CATEGORY_RARITY_UPGRADE_LV");
  local_390 = ERROR_AUCTION_FAIL_SEARCH_BY_CATEGORY_RARITY_UPGRADE_LV;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_398,&local_390,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_3a8 + 8),&local_398);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08094822 to 08094826 has its CatchHandler @ 080948e3 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_3a8,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_3a8 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x16,
          "ERROR_AUCTION_FAIL_SEARCH_BY_CATEGORY_RARITY_UPGRADE");
  local_374 = ERROR_AUCTION_FAIL_SEARCH_BY_CATEGORY_RARITY_UPGRADE;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_37c,&local_374,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_38c + 8),&local_37c);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 080948dc to 080948e0 has its CatchHandler @ 0809499d */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_38c,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_38c + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x17,"ERROR_AUCTION_FAIL_SEARCH_BY_CATEGORY_UPGRADE_LV");
  local_358 = ERROR_AUCTION_FAIL_SEARCH_BY_CATEGORY_UPGRADE_LV;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_360,&local_358,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_370 + 8),&local_360);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08094996 to 0809499a has its CatchHandler @ 08094a57 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_370,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_370 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x18,"ERROR_AUCTION_FAIL_SEARCH_BY_CATEGORY_UPGRADE");
  local_33c = ERROR_AUCTION_FAIL_SEARCH_BY_CATEGORY_UPGRADE;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_344,&local_33c,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_354 + 8),&local_344);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08094a50 to 08094a54 has its CatchHandler @ 08094b11 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_354,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_354 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x19,"ERROR_INVALID_CATEGORY_ID");
  local_320 = ERROR_INVALID_CATEGORY_ID;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_328,&local_320,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_338 + 8),&local_328);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08094b0a to 08094b0e has its CatchHandler @ 08094bcb */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_338,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_338 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x1a,"ERROR_INVALID_RARITY");
  local_304 = ERROR_INVALID_RARITY;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_30c,&local_304,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_31c + 8),&local_30c);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08094bc4 to 08094bc8 has its CatchHandler @ 08094c85 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_31c,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_31c + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x1b,"ERROR_INVALID_LV");
  local_2e8 = ERROR_INVALID_LV;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_2f0,&local_2e8,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_300 + 8),&local_2f0);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08094c7e to 08094c82 has its CatchHandler @ 08094d3f */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_300,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_300 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x1c,"ERROR_INVALID_UPGRADE");
  local_2cc = ERROR_INVALID_UPGRADE;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_2d4,&local_2cc,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_2e4 + 8),&local_2d4);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08094d38 to 08094d3c has its CatchHandler @ 08094df9 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_2e4,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_2e4 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x1d,"ERROR_INVALID_ITEM_COUNT");
  local_2b0 = ERROR_INVALID_ITEM_COUNT;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_2b8,&local_2b0,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_2c8 + 8),&local_2b8);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08094df2 to 08094df6 has its CatchHandler @ 08094eb3 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_2c8,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_2c8 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x1e,"ERROR_AUCTION_EXCEED_REGISTED_ITEM_NUM_");
  local_294 = ERROR_AUCTION_EXCEED_REGISTED_ITEM_NUM_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_29c,&local_294,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_2ac + 8),&local_29c);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08094eac to 08094eb0 has its CatchHandler @ 08094f6d */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_2ac,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_2ac + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x1f,"ERROR_AUCTION_EXCEED_INSTANT_PRICE_");
  local_278 = ERROR_AUCTION_EXCEED_INSTANT_PRICE_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_280,&local_278,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_290 + 8),&local_280);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08094f66 to 08094f6a has its CatchHandler @ 08095027 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_290,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_290 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x20,"ERROR_AUCTION_WRONG_ITEM_UPGRADE_VALUE_");
  local_25c = ERROR_AUCTION_WRONG_ITEM_UPGRADE_VALUE_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_264,&local_25c,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_274 + 8),&local_264);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08095020 to 08095024 has its CatchHandler @ 080950e1 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_274,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_274 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x21,"ERROR_AUCTION_WRONG_AVERAGE_PRICE_");
  local_240 = ERROR_AUCTION_WRONG_AVERAGE_PRICE_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_248,&local_240,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_258 + 8),&local_248);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 080950da to 080950de has its CatchHandler @ 0809519b */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_258,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_258 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x22,"ERROR_AUCTION_INVALID_CHARACTER_ID_");
  local_224 = ERROR_AUCTION_INVALID_CHARACTER_ID_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_22c,&local_224,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_23c + 8),&local_22c);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08095194 to 08095198 has its CatchHandler @ 08095255 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_23c,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_23c + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x23,"ERROR_AUCTION_INVALID_ITEM_ID_");
  local_208 = ERROR_AUCTION_INVALID_ITEM_ID_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_210,&local_208,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_220 + 8),&local_210);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 0809524e to 08095252 has its CatchHandler @ 0809530f */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_220,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_220 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x24,"ERROR_AUCTION_INVALID_AUCTION_ID_");
  local_1ec = ERROR_AUCTION_INVALID_AUCTION_ID_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_1f4,&local_1ec,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_204 + 8),&local_1f4);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08095308 to 0809530c has its CatchHandler @ 080953c9 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_204,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_204 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x25,"ERROR_AUCTION_INVALID_BIDDING_PRICE_");
  local_1d0 = ERROR_AUCTION_INVALID_BIDDING_PRICE_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_1d8,&local_1d0,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_1e8 + 8),&local_1d8);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 080953c2 to 080953c6 has its CatchHandler @ 08095483 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_1e8,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_1e8 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x26,"ERROR_AUCTION_INVALID_PRICE_");
  local_1b4 = ERROR_AUCTION_INVALID_PRICE_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_1bc,&local_1b4,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_1cc + 8),&local_1bc);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 0809547c to 08095480 has its CatchHandler @ 0809553d */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_1cc,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_1cc + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x27,"ERROR_AUCTION_INVALID_ITEM_INFO_");
  local_198 = ERROR_AUCTION_INVALID_ITEM_INFO_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_1a0,&local_198,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_1b0 + 8),&local_1a0);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08095536 to 0809553a has its CatchHandler @ 080955f7 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_1b0,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_1b0 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x28,"ERROR_AUCTION_INVALID_EXPIRED_ITEM_");
  local_17c = ERROR_AUCTION_INVALID_EXPIRED_ITEM_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_184,&local_17c,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_194 + 8),&local_184);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 080955f0 to 080955f4 has its CatchHandler @ 080956b1 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_194,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_194 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x29,"ERROR_AUCTION_INVALID_ARGUMENT_");
  local_160 = ERROR_AUCTION_INVALID_ARGUMENT_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_168,&local_160,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_178 + 8),&local_168);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 080956aa to 080956ae has its CatchHandler @ 0809576b */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_178,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_178 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x2a,"ERROR_AUCTION_REGISTER_UNAUTHORIZE_");
  local_144 = ERROR_AUCTION_REGISTER_UNAUTHORIZE_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_14c,&local_144,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_15c + 8),&local_14c);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08095764 to 08095768 has its CatchHandler @ 08095825 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_15c,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_15c + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x2b,"ERROR_AUCTION_UNREGISTER_UNAUTHORIZE_");
  local_128 = ERROR_AUCTION_UNREGISTER_UNAUTHORIZE_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_130,&local_128,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_140 + 8),&local_130);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 0809581e to 08095822 has its CatchHandler @ 080958df */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_140,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_140 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x2c,"ERROR_AUCTION_NOT_EXIST_REGISTED_ITEM_");
  local_10c = ERROR_AUCTION_NOT_EXIST_REGISTED_ITEM_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_114,&local_10c,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_124 + 8),&local_114);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 080958d8 to 080958dc has its CatchHandler @ 08095999 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_124,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_124 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x2d,"ERROR_AUCTION_BIDDING_MY_ITEM");
  local_f0 = ERROR_AUCTION_BIDDING_MY_ITEM;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_f8,&local_f0,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_108 + 8),&local_f8);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08095992 to 08095996 has its CatchHandler @ 08095a53 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_108,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_108 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x2e,"ERROR_AUCTION_BIDDING_ALREADY");
  local_d4 = ERROR_AUCTION_BIDDING_ALREADY;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_dc,&local_d4,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_ec + 8),&local_dc);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08095a4c to 08095a50 has its CatchHandler @ 08095b0d */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_ec,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_ec + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x2f,"ERROR_AUCTION_BIDDING_MONEY_SHORTAGE");
  local_b8 = ERROR_AUCTION_BIDDING_MONEY_SHORTAGE;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_c0,&local_b8,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_d0 + 8),&local_c0);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08095b06 to 08095b0a has its CatchHandler @ 08095bc7 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_d0,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_d0 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x30,"ERROR_AUCTION_NO_PRIVATE_STORE_OPEN_");
  local_9c = ERROR_AUCTION_NO_PRIVATE_STORE_OPEN_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_a4,&local_9c,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_b4 + 8),&local_a4);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08095bc0 to 08095bc4 has its CatchHandler @ 08095c7b */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_b4,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_b4 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x31,"ERROR_AUCTION_BUSY");
  local_80 = ERROR_AUCTION_BUSY;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_88,&local_80,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_98 + 8),&local_88);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08095c74 to 08095c78 has its CatchHandler @ 08095d20 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_98,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_98 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x32,"ERROR_AUCTION_INVALID_AUCTION_TYPE");
  local_64 = ERROR_AUCTION_INVALID_AUCTION_TYPE;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_6c,&local_64,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_7c + 8),&local_6c);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08095d19 to 08095d1d has its CatchHandler @ 08095dc2 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_7c,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_7c + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x33,"ERROR_AUCTION_NOT_READY");
  local_48 = ERROR_AUCTION_NOT_READY;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_50,&local_48,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_60 + 8),&local_50);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08095dbb to 08095dbf has its CatchHandler @ 08095e61 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_60,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_60 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x34,"ERROR_AUCTION_REGIST_GP_FAIL_ID_DUPLICATE_");
  local_2c = ERROR_AUCTION_REGIST_GP_FAIL_ID_DUPLICATE_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_34,&local_2c,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_44 + 8),&local_34);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08095e5a to 08095e5e has its CatchHandler @ 08095f00 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_44,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_44 + 8),(int)pmVar1);
  sprintf(nsl::___errstr_tmp___,"[%d:%s]",0x36,"ERROR_AUCTION_END_");
  local_10 = ERROR_AUCTION_END_;
  std::make_pair<AUCTION_ERROR_LIST,_char_(&)[2048]>(&local_18,&local_10,&nsl::___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<AUCTION_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_28 + 8),&local_18);
  pmVar1 = &nsl::___errstr_map___;
                    /* try { // try from 08095ef9 to 08095efd has its CatchHandler @ 08095f33 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_28,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&nsl::___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_28 + 8),(int)pmVar1);
  return;
}

// Address: 0x8095f4e
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/AppCommon/AuctionCommon/ServiceError.cpp:96
// Evidence: ev_b42445dc81b4dfc3fb8280eb87997d011e56a60d66287ac8a7e2ac2d6bb11719
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
  }
  return;
}

// Address: 0x8095f8e
// Name: _GLOBAL__I__Z25SetAuctionServiceErrorStrv
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/AppCommon/AuctionCommon/ServiceError.cpp:96
// Evidence: ev_5aa43041ceca0294382104c716750de9d9186e7f4bbc9a9e5720965e8a9f9643
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__Z25SetAuctionServiceErrorStrv(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

// Address: 0x80a8f20
// Name: nsl::InitServiceErrorStr
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/ServiceError.cpp:11
// Evidence: ev_3d5a8a6ebfdd0100c687c840f1e50077feec6c80fac3b6fdbb4bff9637e017f9
/* WARNING: Enum "COMMON_ERROR_LIST": Some values do not have unique names */

void nsl::InitServiceErrorStr(void)

{
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  *pmVar1;
  undefined1 local_98 [16];
  pair<COMMON_ERROR_LIST,_char*> local_88;
  COMMON_ERROR_LIST local_80;
  undefined1 local_7c [16];
  pair<COMMON_ERROR_LIST,_char*> local_6c;
  COMMON_ERROR_LIST local_64;
  undefined1 local_60 [16];
  pair<COMMON_ERROR_LIST,_char*> local_50;
  COMMON_ERROR_LIST local_48;
  undefined1 local_44 [16];
  pair<COMMON_ERROR_LIST,_char*> local_34;
  COMMON_ERROR_LIST local_2c;
  undefined1 local_28 [16];
  pair<COMMON_ERROR_LIST,_char*> local_18;
  COMMON_ERROR_LIST local_10;
  
  sprintf(___errstr_tmp___,"[%d:%s]",0xffffffff,"***GetErrorStr() failed***");
  local_80 = ERROR_NOT_USE;
  std::make_pair<COMMON_ERROR_LIST,_char_(&)[2048]>(&local_88,&local_80,&___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<COMMON_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_98 + 8),&local_88);
  pmVar1 = &___errstr_map___;
                    /* try { // try from 080a8fa9 to 080a8fad has its CatchHandler @ 080a9035 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_98,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_98 + 8),(int)pmVar1);
  sprintf(___errstr_tmp___,"[%d:%s]",0,"ERROR_NONE_");
  local_64 = ERROR_NONE_;
  std::make_pair<COMMON_ERROR_LIST,_char_(&)[2048]>(&local_6c,&local_64,&___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<COMMON_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_7c + 8),&local_6c);
  pmVar1 = &___errstr_map___;
                    /* try { // try from 080a902e to 080a9032 has its CatchHandler @ 080a90d7 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_7c,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_7c + 8),(int)pmVar1);
  sprintf(___errstr_tmp___,"[%d:%s]",1,"ERROR_UNKNOWN_FAIL_");
  local_48 = ERROR_UNKNOWN_FAIL_;
  std::make_pair<COMMON_ERROR_LIST,_char_(&)[2048]>(&local_50,&local_48,&___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<COMMON_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_60 + 8),&local_50);
  pmVar1 = &___errstr_map___;
                    /* try { // try from 080a90d0 to 080a90d4 has its CatchHandler @ 080a9176 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_60,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_60 + 8),(int)pmVar1);
  sprintf(___errstr_tmp___,"[%d:%s]",2,"ERROR_DB_CONNECTION_LOST");
  local_2c = ERROR_DB_CONNECTION_LOST;
  std::make_pair<COMMON_ERROR_LIST,_char_(&)[2048]>(&local_34,&local_2c,&___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<COMMON_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_44 + 8),&local_34);
  pmVar1 = &___errstr_map___;
                    /* try { // try from 080a916f to 080a9173 has its CatchHandler @ 080a9215 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_44,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_44 + 8),(int)pmVar1);
  sprintf(___errstr_tmp___,"[%d:%s]",3,"ERROR_STOP_CALLED_");
  local_10 = ERROR_STOP_CALLED_;
  std::make_pair<COMMON_ERROR_LIST,_char_(&)[2048]>(&local_18,&local_10,&___errstr_tmp___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  pair<COMMON_ERROR_LIST,_char*>
            ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
              *)(local_28 + 8),&local_18);
  pmVar1 = &___errstr_map___;
                    /* try { // try from 080a920e to 080a9212 has its CatchHandler @ 080a9248 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_28,
           (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
            *)&___errstr_map___);
  std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
  ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *)
        (local_28 + 8),(int)pmVar1);
  return;
}

// Address: 0x80a9263
// Name: nsl::GetErrorStr
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/ServiceError.cpp:21
// Evidence: ev_c482f5f6465cbc176d499a46304cafc4a3efdf9dd0c4f846dce613fcd9bbee01
char * nsl::GetErrorStr(int error_no)

{
  bool bVar1;
  TraceLog *this;
  char *pcVar2;
  _Rb_tree_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  local_1c;
  _Rb_tree_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  local_18;
  _Rb_tree_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  local_14;
  _Base_ptr local_10;
  
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
                       iter@[???] */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::find((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
          *)&local_1c,(int *)&___errstr_map___);
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::end((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
         *)&local_18);
  bVar1 = std::
          _Rb_tree_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
          ::operator==(&local_1c,&local_18);
  if (bVar1) {
    this = G_TraceLog();
    TraceLog::sysLog(this,7,"GetErrorStr() failed. error_no : %d\n",error_no);
    local_10 = (_Base_ptr)0xffffffff;
    std::
    map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
    ::find((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)&local_14,(int *)&___errstr_map___);
    std::
    _Rb_tree_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
    ::operator->(&local_14);
    pcVar2 = (char *)std::string::c_str();
  }
  else {
    std::
    _Rb_tree_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
    ::operator->(&local_1c);
    pcVar2 = (char *)std::string::c_str();
  }
  return pcVar2;
}

// Address: 0x80a932e
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/ServiceError.cpp:32
// Evidence: ev_649eb5223ec816dc502037b74b983f79220ebebd960bf5128ee0dea05cc6aa90
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
    std::
    map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
    ::map(&nsl::___errstr_map___);
    __cxa_atexit(std::
                 map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
                 ::~map,&nsl::___errstr_map___,&__dso_handle);
    if (nsl::GlobalInstance<nsl::TraceLog>::sync == '\0') {
      nsl::GlobalInstance<nsl::TraceLog>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock
                (&nsl::GlobalInstance<nsl::TraceLog>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<nsl::TraceLog>::sync,&__dso_handle);
    }
  }
  return;
}

// Address: 0x80a93dc
// Name: _GLOBAL__I__ZN3nsl16___errstr_map___E
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/ServerLib/common_source/ServiceError.cpp:32
// Evidence: ev_af924acd564d4d79c0fee035a1793d339d038d57b14f8a947b247b399bff939d
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN3nsl16___errstr_map___E(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

