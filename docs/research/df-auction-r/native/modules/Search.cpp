/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x807e450
// Name: Search::Search
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:89
// Evidence: ev_db8b494b3814028d02da962f0abe96e2ecaf47d86a8f41466a151d765d17a06e
/* DWARF original prototype: void Search(Search * this) */

void __thiscall Search::Search(Search *this)

{
  this->_vptr_Search = (_func_int_varargs **)&PTR__Search_0815bba8;
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::map(&this->mCategoryNextContainer);
                    /* try { // try from 0807e478 to 0807e47c has its CatchHandler @ 0807e53d */
  std::
  map<long_unsigned_int,_Search::TUpgradeContainer*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>_>
  ::map(&this->mItemIdUpgradeContainer);
                    /* try { // try from 0807e486 to 0807e48a has its CatchHandler @ 0807e525 */
  std::
  map<short_unsigned_int,_Search::TRarityUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>_>
  ::map(&this->mCategoryRarityUpgradeLvContainer);
                    /* try { // try from 0807e494 to 0807e498 has its CatchHandler @ 0807e50d */
  std::
  map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
  ::map(&this->mCategoryRarityUpgradeContainer);
                    /* try { // try from 0807e4a2 to 0807e4a6 has its CatchHandler @ 0807e4f5 */
  std::
  map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
  ::map(&this->mCategoryUpgradeLvContainer);
                    /* try { // try from 0807e4b0 to 0807e4b4 has its CatchHandler @ 0807e4dd */
  std::
  map<short_unsigned_int,_Search::TUpgradeContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>_>
  ::map(&this->mCategoryUpgradeContainer);
                    /* try { // try from 0807e4bb to 0807e4bf has its CatchHandler @ 0807e4c5 */
  InitializeCategoryNextContainerData(this);
  return;
}

// Address: 0x807e562
// Name: Search::~Search
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:94
// Evidence: ev_6461f54db13e89cc5194ca35013bc3ba66197a5865d17919d18a3c4ab98ad299
/* WARNING: Removing unreachable block (ram,0x0807e680) */
/* DWARF original prototype: void ~Search(Search * this, int __in_chrg) */

void __thiscall Search::~Search(Search *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  this->_vptr_Search = (_func_int_varargs **)&PTR__Search_0815bba8;
                    /* try { // try from 0807e57c to 0807e580 has its CatchHandler @ 0807e583 */
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::clear(&this->mCategoryNextContainer);
                    /* try { // try from 0807e5a4 to 0807e5a8 has its CatchHandler @ 0807e5ab */
  std::
  map<short_unsigned_int,_Search::TUpgradeContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>_>
  ::~map(&this->mCategoryUpgradeContainer,in_stack_ffffffe8);
                    /* try { // try from 0807e5cc to 0807e5d0 has its CatchHandler @ 0807e5d3 */
  std::
  map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
  ::~map(&this->mCategoryUpgradeLvContainer,in_stack_ffffffe8);
                    /* try { // try from 0807e5f4 to 0807e5f8 has its CatchHandler @ 0807e5fb */
  std::
  map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
  ::~map(&this->mCategoryRarityUpgradeContainer,in_stack_ffffffe8);
                    /* try { // try from 0807e61c to 0807e620 has its CatchHandler @ 0807e623 */
  std::
  map<short_unsigned_int,_Search::TRarityUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>_>
  ::~map(&this->mCategoryRarityUpgradeLvContainer,in_stack_ffffffe8);
                    /* try { // try from 0807e644 to 0807e648 has its CatchHandler @ 0807e64b */
  std::
  map<long_unsigned_int,_Search::TUpgradeContainer*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>_>
  ::~map(&this->mItemIdUpgradeContainer,in_stack_ffffffe8);
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::~map(&this->mCategoryNextContainer,in_stack_ffffffe8);
  return;
}

// Address: 0x807e692
// Name: Search::~Search
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:94
// Evidence: ev_b9502bc869fa5b63dc74e2034fe76117c766d2748eda8652a68deaa3c77b71b2
/* DWARF original prototype: void ~Search(Search * this, int __in_chrg) */

void __thiscall Search::~Search(Search *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  ~Search(this,in_stack_ffffffe8);
  operator_delete(this);
  return;
}

// Address: 0x807e6b0
// Name: Search::InitializeCategoryNextContainerData
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:106
// Evidence: ev_2af39b616aa8d1c41d71739f9dbbf3b01a96d4c55b63573b4cc3ecdd55b335e4
/* DWARF original prototype: void InitializeCategoryNextContainerData(Search * this) */

void __thiscall Search::InitializeCategoryNextContainerData(Search *this)

{
  int local_404;
  undefined1 local_400 [20];
  ENUM_ITEM_CATEGORY_LIST local_3ec [2];
  undefined1 local_3e4 [20];
  ENUM_ITEM_CATEGORY_LIST local_3d0 [2];
  undefined1 local_3c8 [20];
  ENUM_ITEM_CATEGORY_LIST local_3b4 [2];
  undefined1 local_3ac [20];
  ENUM_ITEM_CATEGORY_LIST local_398 [2];
  undefined1 local_390 [20];
  ENUM_ITEM_CATEGORY_LIST local_37c [2];
  undefined1 local_374 [20];
  ENUM_ITEM_CATEGORY_LIST local_360 [2];
  undefined1 local_358 [20];
  ENUM_ITEM_CATEGORY_LIST local_344 [2];
  undefined1 local_33c [20];
  ENUM_ITEM_CATEGORY_LIST local_328 [2];
  undefined1 local_320 [20];
  ENUM_ITEM_CATEGORY_LIST local_30c [2];
  undefined1 local_304 [20];
  ENUM_ITEM_CATEGORY_LIST local_2f0 [2];
  undefined1 local_2e8 [20];
  ENUM_ITEM_CATEGORY_LIST local_2d4 [2];
  undefined1 local_2cc [20];
  ENUM_ITEM_CATEGORY_LIST local_2b8 [2];
  undefined1 local_2b0 [20];
  ENUM_ITEM_CATEGORY_LIST local_29c [2];
  undefined1 local_294 [20];
  ENUM_ITEM_CATEGORY_LIST local_280 [2];
  undefined1 local_278 [20];
  ENUM_ITEM_CATEGORY_LIST local_264 [2];
  undefined1 local_25c [20];
  ENUM_ITEM_CATEGORY_LIST local_248 [2];
  undefined1 local_240 [20];
  ENUM_ITEM_CATEGORY_LIST local_22c [2];
  undefined1 local_224 [20];
  ENUM_ITEM_CATEGORY_LIST local_210 [2];
  undefined1 local_208 [20];
  size_t local_1f4;
  undefined1 local_1f0 [20];
  ENUM_ITEM_CATEGORY_LIST local_1dc [2];
  undefined1 local_1d4 [20];
  ENUM_ITEM_CATEGORY_LIST local_1c0 [2];
  undefined1 local_1b8 [20];
  ENUM_ITEM_CATEGORY_LIST local_1a4 [2];
  undefined1 local_19c [20];
  ENUM_ITEM_CATEGORY_LIST local_188 [2];
  undefined1 local_180 [20];
  ENUM_ITEM_CATEGORY_LIST local_16c [2];
  undefined1 local_164 [20];
  ENUM_ITEM_CATEGORY_LIST local_150 [2];
  undefined1 local_148 [20];
  ENUM_ITEM_CATEGORY_LIST local_134 [2];
  undefined1 local_12c [20];
  ENUM_ITEM_CATEGORY_LIST local_118 [2];
  undefined1 local_110 [20];
  ENUM_ITEM_CATEGORY_LIST local_fc [2];
  undefined1 local_f4 [20];
  ENUM_ITEM_CATEGORY_LIST local_e0 [2];
  undefined1 local_d8 [20];
  ENUM_ITEM_CATEGORY_LIST local_c4 [2];
  undefined1 local_bc [20];
  ENUM_ITEM_CATEGORY_LIST local_a8 [2];
  undefined1 local_a0 [20];
  ENUM_ITEM_CATEGORY_LIST local_8c [2];
  undefined1 local_84 [20];
  ENUM_ITEM_CATEGORY_LIST local_70 [2];
  undefined1 local_68 [20];
  ENUM_ITEM_CATEGORY_LIST local_54 [2];
  undefined1 local_4c [20];
  ENUM_ITEM_CATEGORY_LIST local_38 [2];
  undefined1 local_30 [20];
  ENUM_ITEM_CATEGORY_LIST local_1c [6];
  
                    /* Unresolved local var: int i@[???]
                       Unresolved local var: int j@[???]
                       Unresolved local var: int first_element@[???] */
  local_3ec[0] = CATEGORY_WEAPON_LAST;
  local_3ec[1] = 10000;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_400 + 0xc),
             local_3ec + 1,local_3ec);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_400 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_400 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_400,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_3d0[0] = CATEGORY_SWORD_MAN_LAST;
  local_3d0[1] = 0x2775;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_3e4 + 0xc),
             local_3d0 + 1,local_3d0);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_3e4 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_3e4 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_3e4,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_3b4[0] = CATEGORY_FIGHTER_LAST;
  local_3b4[1] = 0x27d9;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_3c8 + 0xc),
             local_3b4 + 1,local_3b4);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_3c8 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_3c8 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_3c8,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_398[0] = CATEGORY_GUNNER_LAST;
  local_398[1] = 0x283d;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_3ac + 0xc),
             local_398 + 1,local_398);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_3ac + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_3ac + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_3ac,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_37c[0] = CATEGORY_MAGE_LAST;
  local_37c[1] = 0x28a1;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_390 + 0xc),
             local_37c + 1,local_37c);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_390 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_390 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_390,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_360[0] = CATEGORY_PRIEST_LAST;
  local_360[1] = 0x2905;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_374 + 0xc),
             local_360 + 1,local_360);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_374 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_374 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_374,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_344[0] = CATEGORY_THIEF_LAST;
  local_344[1] = 0x2969;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_358 + 0xc),
             local_344 + 1,local_344);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_358 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_358 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_358,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_328[0] = CATEGORY_AT_FIGHTER_LAST;
  local_328[1] = 0x29cd;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_33c + 0xc),
             local_328 + 1,local_328);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_33c + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_33c + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_33c,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_30c[0] = CATEGORY_DEFENCE_LAST;
  local_30c[1] = 11000;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_320 + 0xc),
             local_30c + 1,local_30c);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_320 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_320 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_320,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_2f0[0] = CATEGORY_CLOTH_LAST;
  local_2f0[1] = 0x2af9;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_304 + 0xc),
             local_2f0 + 1,local_2f0);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_304 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_304 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_304,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_2d4[0] = CATEGORY_LEATHER_LAST;
  local_2d4[1] = 0x2b5c;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_2e8 + 0xc),
             local_2d4 + 1,local_2d4);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_2e8 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_2e8 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_2e8,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_2b8[0] = CATEGORY_LIGHT_LAST;
  local_2b8[1] = 0x2bc0;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_2cc + 0xc),
             local_2b8 + 1,local_2b8);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_2cc + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_2cc + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_2cc,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_29c[0] = CATEGORY_HEAVY_LAST;
  local_29c[1] = 0x2c24;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_2b0 + 0xc),
             local_29c + 1,local_29c);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_2b0 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_2b0 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_2b0,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_280[0] = CATEGORY_METAL_LAST;
  local_280[1] = 0x2c88;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_294 + 0xc),
             local_280 + 1,local_280);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_294 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_294 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_294,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_264[0] = CATEGORY_ACCESSARY_LAST;
  local_264[1] = 12000;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_278 + 0xc),
             local_264 + 1,local_264);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_278 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_278 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_278,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_248[0] = CATEGORY_STACKABLE_LAST;
  local_248[1] = 13000;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_25c + 0xc),
             local_248 + 1,local_248);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_25c + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_25c + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_25c,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_22c[0] = CATEGORY_CREATURE_LAST;
  local_22c[1] = 14000;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_240 + 0xc),
             local_22c + 1,local_22c);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_240 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_240 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_240,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_210[0] = CATEGORY_AVATAR_LAST;
  local_210[1] = 15000;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_224 + 0xc),
             local_210 + 1,local_210);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_224 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_224 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_224,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  for (local_1c[3] = 0; (int)local_1c[3] < 6; local_1c[3] = local_1c[3] + 1) {
    local_404 = InitializeCategoryNextContainerData::lexical_block_0::AVATAR_CATEGORY_START_INDEXES
                [local_1c[3]];
    for (local_1c[2] = 0; (int)local_1c[2] < 9; local_1c[2] = local_1c[2] + 1) {
      local_1f4 = local_404 + 10;
      std::make_pair<int&,_int>((pair<int,_int> *)(local_208 + 0xc),&local_404,(int *)&local_1f4);
      std::pair<const_short_unsigned_int,_short_unsigned_int>::pair<int,_int>
                ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_208 + 8),
                 (pair<int,_int> *)(local_208 + 0xc));
      std::
      map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
      ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
                *)local_208,
               (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
      local_404 = local_404 + 100;
    }
  }
  local_1dc[0] = CATEGORY_CLONE_AVATAR_LAST;
  local_1dc[1] = 17000;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_1f0 + 0xc),
             local_1dc + 1,local_1dc);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_1f0 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_1f0 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_1f0,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_1c0[0] = CATEGORY_EMBLEM_AVATAR_LAST;
  local_1c0[1] = 19000;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_1d4 + 0xc),
             local_1c0 + 1,local_1c0);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_1d4 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_1d4 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_1d4,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_1a4[0] = CATEGORY_CLONE_EMBLEM_AVATAR_LAST;
  local_1a4[1] = 21000;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_1b8 + 0xc),
             local_1a4 + 1,local_1a4);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_1b8 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_1b8 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_1b8,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_188[0] = CATEGORY_NORMAL_EMBLEM_AVATAR_LAST;
  local_188[1] = 23000;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_19c + 0xc),
             local_188 + 1,local_188);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_19c + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_19c + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_19c,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_16c[0] = CATEGORY_CLONE_NORMAL_EMBLEM_AVATAR_LAST;
  local_16c[1] = 25000;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_180 + 0xc),
             local_16c + 1,local_16c);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_180 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_180 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_180,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_150[0] = CATEGORY_STACKABLE_EMBLEM_LAST;
  local_150[1] = 30000;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_164 + 0xc),
             local_150 + 1,local_150);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_164 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_164 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_164,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_134[0] = CATEGORY_STACKABLE_EMBLEM_M_LAST;
  local_134[1] = 0x7594;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_148 + 0xc),
             local_134 + 1,local_134);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_148 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_148 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_148,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_118[0] = CATEGORY_ETC_LAST;
  local_118[1] = 34000;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_12c + 0xc),
             local_118 + 1,local_118);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_12c + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_12c + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_12c,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_fc[0] = CATEGORY_RECIPE_LAST;
  local_fc[1] = 31000;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_110 + 0xc),
             local_fc + 1,local_fc);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_110 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_110 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_110,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_e0[0] = CATEGORY_RECIPE_WEAPON_LAST;
  local_e0[1] = 0x7919;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_f4 + 0xc),local_e0 + 1
             ,local_e0);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_f4 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_f4 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_f4,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_c4[0] = CATEGORY_RECIPE_DEFENCE_LAST;
  local_c4[1] = 0x797d;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_d8 + 0xc),local_c4 + 1
             ,local_c4);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_d8 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_d8 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_d8,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_a8[0] = CATEGORY_RECIPE_ACCESSARY_LAST;
  local_a8[1] = 0x79e1;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_bc + 0xc),local_a8 + 1
             ,local_a8);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_bc + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_bc + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_bc,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_8c[0] = CATEGORY_RECIPE_SPECIAL_EQUIPMENT_LAST;
  local_8c[1] = 0x7a45;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_a0 + 0xc),local_8c + 1
             ,local_8c);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_a0 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_a0 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_a0,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_70[0] = CATEGORY_SPECIAL_EQUIPMENT_LAST;
  local_70[1] = 32000;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_84 + 0xc),local_70 + 1
             ,local_70);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_84 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_84 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_84,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_54[0] = CATEGORY_EXPERT_LAST;
  local_54[1] = 33000;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_68 + 0xc),local_54 + 1
             ,local_54);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_68 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_68 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_68,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_38[0] = CATEGORY_SPECIAL_EQUIPMENT_SUPPORT_LAST;
  local_38[1] = 0x7d01;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_4c + 0xc),local_38 + 1
             ,local_38);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_4c + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_4c + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_4c,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  local_1c[0] = CATEGORY_SPECIAL_EQUIPMENT_MAGIC_STONE_LAST;
  local_1c[1] = 0x7d64;
  std::make_pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_30 + 0xc),local_1c + 1
             ,local_1c);
  std::pair<const_short_unsigned_int,_short_unsigned_int>::
  pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST>
            ((pair<const_short_unsigned_int,_short_unsigned_int> *)(local_30 + 8),
             (pair<ENUM_ITEM_CATEGORY_LIST,_ENUM_ITEM_CATEGORY_LIST> *)(local_30 + 0xc));
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::insert((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
            *)local_30,
           (pair<const_short_unsigned_int,_short_unsigned_int> *)&this->mCategoryNextContainer);
  return;
}

// Address: 0x807f740
// Name: Search::FindNextSameLevelCategory
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:224
// Evidence: ev_3356aba3f0aa0b1caaffdc7173928099730437abb9fd897da6edc3fada648e08
/* DWARF original prototype: WORD FindNextSameLevelCategory(Search * this, WORD category) */

WORD __thiscall Search::FindNextSameLevelCategory(Search *this,WORD category)

{
  bool bVar1;
  pair<const_short_unsigned_int,_short_unsigned_int> *ppVar2;
  _Base_ptr local_24;
  undefined2 local_20;
  _Rb_tree_iterator<std::pair<const_short_unsigned_int,_short_unsigned_int>_> local_18;
  _Rb_tree_iterator<std::pair<const_short_unsigned_int,_short_unsigned_int>_> local_14 [4];
  
  local_20 = category;
                    /* Unresolved local var: int next_same_level_category@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>
                       iter@[???] */
  std::_Rb_tree_iterator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>::
  _Rb_tree_iterator(&local_18);
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::find((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
          *)&local_24,(ushort *)&this->mCategoryNextContainer);
  local_18._M_node = local_24;
  std::
  map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
  ::end((map<short_unsigned_int,_short_unsigned_int,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>_>
         *)local_14);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>::
          operator==(&local_18,local_14);
  if (!bVar1) {
    ppVar2 = std::_Rb_tree_iterator<std::pair<const_short_unsigned_int,_short_unsigned_int>_>::
             operator->(&local_18);
    local_20 = ppVar2->second;
  }
  return local_20;
}

// Address: 0x807f7ce
// Name: Search::OperateByRefine
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:245
// Evidence: ev_604ce32c7bef0fb791691d4b3de9a408d45e91746bcb8710d3404416278ccbaf
/* DWARF original prototype: DWORD OperateByRefine(Search * this, TOperate * pOperate,
   PRefineContainer pParent) */

DWORD __thiscall Search::OperateByRefine(Search *this,TOperate *pOperate,PRefineContainer pParent)

{
  binder2nd<std::equal_to<Search::AuctionId>_> __pred;
  bool bVar1;
  multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>
  *this_00;
  pair<const_unsigned_char,_Search::TAuctionIdContainer*> *ppVar2;
  _Base_ptr local_90;
  _Rb_tree_const_iterator<Search::AuctionId> local_8c;
  _Base_ptr local_88;
  _Base_ptr local_84;
  _Base_ptr local_80;
  size_t local_7c;
  undefined4 local_78;
  int local_74;
  _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_> local_70;
  BYTE local_69;
  undefined1 local_68 [12];
  pair<const_unsigned_char,_Search::TAuctionIdContainer*> local_5c;
  pair<unsigned_char,_Search::TAuctionIdContainer*> local_54;
  undefined1 local_4c [8];
  _Base_ptr local_44;
  _Base_ptr local_40;
  _Base_ptr local_3c;
  size_t local_38;
  equal_to<Search::AuctionId> local_31;
  _Rb_tree_const_iterator<Search::AuctionId> local_30;
  _Rb_tree_const_iterator<Search::AuctionId> local_2c;
  multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>
  local_28;
  
                    /* Unresolved local var: PAuctionIdContainer * pp_container@[???]
                       Unresolved local var: PAuctionIdContainer p_container@[???]
                       Unresolved local var: BYTE key@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>
                       pos@[???] */
  local_28._M_t._M_impl._M_header._M_color = _S_red;
  local_69 = pOperate->refine;
  std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>::
  _Rb_tree_iterator(&local_70);
  std::
  map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
  ::find((map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
          *)&local_90,(uchar *)pParent);
  local_70._M_node = local_90;
  std::
  map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
  ::end((map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
         *)local_68);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>::
          operator==((_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>
                      *)local_68,&local_70);
  if (bVar1) {
    if (pOperate->operation == STATE_DELETE) {
      return 0x13;
    }
    local_28._M_t._M_impl._M_header._M_color = (_Rb_tree_color)operator_new(4);
    if ((_Base_ptr)local_28._M_t._M_impl._M_header._M_color == (_Base_ptr)0x0) {
      return 9;
    }
    this_00 = operator_new(0x18);
                    /* try { // try from 0807f894 to 0807f898 has its CatchHandler @ 0807f89b */
    std::
    multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>::
    multiset(this_00);
    *(_Rb_tree_color *)local_28._M_t._M_impl._M_header._M_color = (_Rb_tree_color)this_00;
    if ((TAuctionIdContainer *)*(_Rb_tree_color *)local_28._M_t._M_impl._M_header._M_color ==
        (TAuctionIdContainer *)0x0) {
      return 9;
    }
    std::make_pair<BYTE&,_Search::TAuctionIdContainer*&>
              (&local_54,&local_69,(TAuctionIdContainer **)local_28._M_t._M_impl._M_header._M_color)
    ;
    std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>::
    pair<unsigned_char,_Search::TAuctionIdContainer*>(&local_5c,&local_54);
    std::
    map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
    ::insert((map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
              *)(local_68 + 4),(pair<const_unsigned_char,_Search::TAuctionIdContainer*> *)pParent);
    std::
    map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
    ::find((map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
            *)&local_90,(uchar *)pParent);
    local_70._M_node = local_90;
    std::
    map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
    ::end((map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
           *)local_4c);
    bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>::
            operator==((_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>
                        *)local_4c,&local_70);
    if (bVar1) {
      return 0xe;
    }
  }
  ppVar2 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>::
           operator->(&local_70);
  local_28._M_t._M_impl._M_header._M_parent = (_Base_ptr)ppVar2->second;
  if (pOperate->operation == STATE_INSERT) {
                    /* Unresolved local var: AuctionId id@[???] */
    local_78 = *(undefined4 *)((int)&pOperate->auctionId + 4);
    local_7c = (size_t)pOperate->auctionId;
    local_74 = pOperate->instantPrice;
    std::
    multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>::
    insert((multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>
            *)(local_4c + 4),(AuctionId *)local_28._M_t._M_impl._M_header._M_parent);
  }
  else if (pOperate->operation == STATE_DELETE) {
                    /* Unresolved local var: AuctionId id@[???]
                       Unresolved local var: _Rb_tree_const_iterator<Search::AuctionId>
                       find_pos@[???] */
    local_84 = *(_Base_ptr *)((int)&pOperate->auctionId + 4);
    local_88 = *(_Base_ptr *)&pOperate->auctionId;
    local_80 = (_Base_ptr)pOperate->instantPrice;
    std::bind2nd<std::equal_to<Search::AuctionId>,_Search::AuctionId>
              ((binder2nd<std::equal_to<Search::AuctionId>_> *)&local_44,&local_31,
               (AuctionId *)&local_88);
    std::
    multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>::
    end((multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>
         *)&local_30);
    std::
    multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>::
    begin((multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>
           *)&local_2c);
    __pred.value.auctionId._0_4_ = local_40;
    __pred._0_4_ = local_44;
    __pred.value.auctionId._4_4_ = local_3c;
    __pred.value.instantPrice = local_38;
    std::
    find_if<std::_Rb_tree_const_iterator<Search::AuctionId>,_std::binder2nd<std::equal_to<Search::AuctionId>_>_>
              (&local_8c,local_2c,local_30,__pred);
    std::
    multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>::
    end(&local_28);
    bVar1 = std::_Rb_tree_const_iterator<Search::AuctionId>::operator!=
                      (&local_8c,(_Rb_tree_const_iterator<Search::AuctionId> *)&local_28);
    if (bVar1) {
      std::
      multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>
      ::erase((multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>
               *)local_28._M_t._M_impl._M_header._M_parent,local_8c);
    }
  }
  return 0;
}

// Address: 0x807faca
// Name: Search::OperateByUpgrade
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:295
// Evidence: ev_c1d03d021fd6592f609c183d2ed59eda803a6821151a6ad87acf7939c621b6f4
/* DWARF original prototype: DWORD OperateByUpgrade(Search * this, TOperate * pOperate,
   PUpgradeContainer pParent) */

DWORD __thiscall Search::OperateByUpgrade(Search *this,TOperate *pOperate,PUpgradeContainer pParent)

{
  bool bVar1;
  map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
  *this_00;
  pair<const_unsigned_char,_Search::TRefineContainer*> *ppVar2;
  DWORD DVar3;
  _Base_ptr local_60 [3];
  _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_> local_54;
  _Base_ptr local_50;
  undefined1 local_49;
  undefined1 local_48 [12];
  pair<const_unsigned_char,_Search::TRefineContainer*> local_3c;
  pair<long_unsigned_int,_Search::TRefineContainer*> local_34;
  undefined1 local_29;
  map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
  local_28;
  
                    /* Unresolved local var: PRefineContainer * pp_container@[???]
                       Unresolved local var: PRefineContainer p_container@[???]
                       Unresolved local var: ulong key@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>
                       pos@[???] */
  local_28._M_t._M_impl._M_header._M_color = _S_red;
  local_50 = (_Base_ptr)(uint)pOperate->upgrade;
  std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>::
  _Rb_tree_iterator(&local_54);
  local_49 = SUB41(local_50,0);
  std::
  map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
  ::find((map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
          *)local_60,(uchar *)pParent);
  local_54._M_node = local_60[0];
  std::
  map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
  ::end((map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
         *)local_48);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>::
          operator==((_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>
                      *)local_48,&local_54);
  if (bVar1) {
    if (pOperate->operation == STATE_DELETE) {
      return 0x13;
    }
    local_28._M_t._M_impl._M_header._M_color = (_Rb_tree_color)operator_new(4);
    if ((TRefineContainer **)local_28._M_t._M_impl._M_header._M_color == (TRefineContainer **)0x0) {
      return 9;
    }
    this_00 = operator_new(0x18);
                    /* try { // try from 0807fb90 to 0807fb94 has its CatchHandler @ 0807fb97 */
    std::
    map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
    ::map(this_00);
    *(map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
      **)local_28._M_t._M_impl._M_header._M_color = this_00;
    if (*(TRefineContainer **)local_28._M_t._M_impl._M_header._M_color == (TRefineContainer *)0x0) {
      return 9;
    }
    std::make_pair<long_unsigned_int&,_Search::TRefineContainer*&>
              (&local_34,(ulong *)&local_50,
               (TRefineContainer **)local_28._M_t._M_impl._M_header._M_color);
    std::pair<const_unsigned_char,_Search::TRefineContainer*>::
    pair<long_unsigned_int,_Search::TRefineContainer*>(&local_3c,&local_34);
    std::
    map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
    ::insert((map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
              *)(local_48 + 4),(pair<const_unsigned_char,_Search::TRefineContainer*> *)pParent);
    local_29 = SUB41(local_50,0);
    std::
    map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
    ::find((map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
            *)local_60,(uchar *)pParent);
    local_54._M_node = local_60[0];
    std::
    map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
    ::end(&local_28);
    bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>::
            operator==((_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>
                        *)&local_28,&local_54);
    if (bVar1) {
      return 0xe;
    }
  }
  ppVar2 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>::
           operator->(&local_54);
  local_28._M_t._M_impl._M_header._M_parent = (_Base_ptr)ppVar2->second;
  DVar3 = OperateByRefine(this,pOperate,(PRefineContainer)local_28._M_t._M_impl._M_header._M_parent)
  ;
  if (DVar3 == 0) {
    DVar3 = 0;
  }
  else {
    DVar3 = 0xe;
  }
  return DVar3;
}

// Address: 0x807fcb8
// Name: Search::OperateByItemIdUpgrade
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:404
// Evidence: ev_fb61f4da59711c0fef1c41ec4fc450986cd17413bb02d5e6755a21833c1b5ac4
/* DWARF original prototype: DWORD OperateByItemIdUpgrade(Search * this, TOperate * pOperate,
   PItemIdUpgradeContainer pParent) */

DWORD __thiscall
Search::OperateByItemIdUpgrade(Search *this,TOperate *pOperate,PItemIdUpgradeContainer pParent)

{
  bool bVar1;
  map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
  *this_00;
  pair<const_long_unsigned_int,_Search::TUpgradeContainer*> *ppVar2;
  DWORD DVar3;
  _Base_ptr local_50;
  _Rb_tree_iterator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_> local_4c;
  _Base_ptr local_48;
  undefined1 local_44 [12];
  pair<const_long_unsigned_int,_Search::TUpgradeContainer*> local_38;
  pair<long_unsigned_int,_Search::TUpgradeContainer*> local_30;
  map<long_unsigned_int,_Search::TUpgradeContainer*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>_>
  local_28;
  
                    /* Unresolved local var: PUpgradeContainer * pp_container@[???]
                       Unresolved local var: PUpgradeContainer p_container@[???]
                       Unresolved local var: ulong key@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>
                       pos@[???] */
  local_28._M_t._M_impl._M_header._M_color = _S_red;
  local_48 = (_Base_ptr)pOperate->itemId;
  std::_Rb_tree_iterator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>::
  _Rb_tree_iterator(&local_4c);
  std::
  map<long_unsigned_int,_Search::TUpgradeContainer*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>_>
  ::find((map<long_unsigned_int,_Search::TUpgradeContainer*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>_>
          *)&local_50,(ulong *)pParent);
  local_4c._M_node = local_50;
  std::
  map<long_unsigned_int,_Search::TUpgradeContainer*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>_>
  ::end((map<long_unsigned_int,_Search::TUpgradeContainer*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>_>
         *)local_44);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>::
          operator==((_Rb_tree_iterator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>
                      *)local_44,&local_4c);
  if (bVar1) {
    if (pOperate->operation == STATE_DELETE) {
      return 0x13;
    }
    local_28._M_t._M_impl._M_header._M_color = (_Rb_tree_color)operator_new(4);
    if ((TUpgradeContainer **)local_28._M_t._M_impl._M_header._M_color == (TUpgradeContainer **)0x0)
    {
      return 9;
    }
    this_00 = operator_new(0x18);
                    /* try { // try from 0807fd73 to 0807fd77 has its CatchHandler @ 0807fd7a */
    std::
    map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
    ::map(this_00);
    *(map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
      **)local_28._M_t._M_impl._M_header._M_color = this_00;
    if (*(TUpgradeContainer **)local_28._M_t._M_impl._M_header._M_color == (TUpgradeContainer *)0x0)
    {
      return 9;
    }
    std::make_pair<long_unsigned_int&,_Search::TUpgradeContainer*&>
              (&local_30,(ulong *)&local_48,
               (TUpgradeContainer **)local_28._M_t._M_impl._M_header._M_color);
    std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>::
    pair<long_unsigned_int,_Search::TUpgradeContainer*>(&local_38,&local_30);
    std::
    map<long_unsigned_int,_Search::TUpgradeContainer*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>_>
    ::insert((map<long_unsigned_int,_Search::TUpgradeContainer*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>_>
              *)(local_44 + 4),(pair<const_long_unsigned_int,_Search::TUpgradeContainer*> *)pParent)
    ;
    std::
    map<long_unsigned_int,_Search::TUpgradeContainer*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>_>
    ::find((map<long_unsigned_int,_Search::TUpgradeContainer*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>_>
            *)&local_50,(ulong *)pParent);
    local_4c._M_node = local_50;
    std::
    map<long_unsigned_int,_Search::TUpgradeContainer*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>_>
    ::end(&local_28);
    bVar1 = std::_Rb_tree_iterator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>
            ::operator==((_Rb_tree_iterator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>
                          *)&local_28,&local_4c);
    if (bVar1) {
      return 0xe;
    }
  }
  ppVar2 = std::_Rb_tree_iterator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>::
           operator->(&local_4c);
  local_28._M_t._M_impl._M_header._M_parent = (_Base_ptr)ppVar2->second;
  DVar3 = OperateByUpgrade(this,pOperate,
                           (PUpgradeContainer)local_28._M_t._M_impl._M_header._M_parent);
  if (DVar3 == 0) {
    DVar3 = 0;
  }
  else {
    DVar3 = 0xe;
  }
  return DVar3;
}

// Address: 0x807fe94
// Name: Search::OperateByLv
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:423
// Evidence: ev_703323529ffd3c040c8252fd3b39974f13374e62a43db2c25d93b3a14eb9646a
/* DWARF original prototype: DWORD OperateByLv(Search * this, TOperate * pOperate, PLvContainer
   pParent) */

DWORD __thiscall Search::OperateByLv(Search *this,TOperate *pOperate,PLvContainer pParent)

{
  binder2nd<std::equal_to<Search::AuctionId>_> __pred;
  bool bVar1;
  multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>
  *this_00;
  pair<const_unsigned_char,_Search::TAuctionIdContainer*> *ppVar2;
  _Base_ptr local_90;
  _Rb_tree_const_iterator<Search::AuctionId> local_8c;
  _Base_ptr local_88;
  _Base_ptr local_84;
  _Base_ptr local_80;
  size_t local_7c;
  undefined4 local_78;
  int local_74;
  _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_> local_70;
  BYTE local_69;
  undefined1 local_68 [12];
  pair<const_unsigned_char,_Search::TAuctionIdContainer*> local_5c;
  pair<unsigned_char,_Search::TAuctionIdContainer*> local_54;
  undefined1 local_4c [8];
  _Base_ptr local_44;
  _Base_ptr local_40;
  _Base_ptr local_3c;
  size_t local_38;
  equal_to<Search::AuctionId> local_31;
  _Rb_tree_const_iterator<Search::AuctionId> local_30;
  _Rb_tree_const_iterator<Search::AuctionId> local_2c;
  multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>
  local_28;
  
                    /* Unresolved local var: PAuctionIdContainer * pp_container@[???]
                       Unresolved local var: PAuctionIdContainer p_container@[???]
                       Unresolved local var: BYTE key@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>
                       pos@[???] */
  local_28._M_t._M_impl._M_header._M_color = _S_red;
  local_69 = pOperate->lv;
  std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>::
  _Rb_tree_iterator(&local_70);
  std::
  map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
  ::find((map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
          *)&local_90,(uchar *)pParent);
  local_70._M_node = local_90;
  std::
  map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
  ::end((map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
         *)local_68);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>::
          operator==((_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>
                      *)local_68,&local_70);
  if (bVar1) {
    if (pOperate->operation == STATE_DELETE) {
      return 0x13;
    }
    local_28._M_t._M_impl._M_header._M_color = (_Rb_tree_color)operator_new(4);
    if ((_Base_ptr)local_28._M_t._M_impl._M_header._M_color == (_Base_ptr)0x0) {
      return 9;
    }
    this_00 = operator_new(0x18);
                    /* try { // try from 0807ff5a to 0807ff5e has its CatchHandler @ 0807ff61 */
    std::
    multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>::
    multiset(this_00);
    *(_Rb_tree_color *)local_28._M_t._M_impl._M_header._M_color = (_Rb_tree_color)this_00;
    if ((TAuctionIdContainer *)*(_Rb_tree_color *)local_28._M_t._M_impl._M_header._M_color ==
        (TAuctionIdContainer *)0x0) {
      return 9;
    }
    std::make_pair<BYTE&,_Search::TAuctionIdContainer*&>
              (&local_54,&local_69,(TAuctionIdContainer **)local_28._M_t._M_impl._M_header._M_color)
    ;
    std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>::
    pair<unsigned_char,_Search::TAuctionIdContainer*>(&local_5c,&local_54);
    std::
    map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
    ::insert((map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
              *)(local_68 + 4),(pair<const_unsigned_char,_Search::TAuctionIdContainer*> *)pParent);
    std::
    map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
    ::find((map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
            *)&local_90,(uchar *)pParent);
    local_70._M_node = local_90;
    std::
    map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
    ::end((map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
           *)local_4c);
    bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>::
            operator==((_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>
                        *)local_4c,&local_70);
    if (bVar1) {
      return 0x11;
    }
  }
  ppVar2 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>::
           operator->(&local_70);
  local_28._M_t._M_impl._M_header._M_parent = (_Base_ptr)ppVar2->second;
  if (pOperate->operation == STATE_INSERT) {
                    /* Unresolved local var: AuctionId id@[???] */
    local_78 = *(undefined4 *)((int)&pOperate->auctionId + 4);
    local_7c = (size_t)pOperate->auctionId;
    local_74 = pOperate->instantPrice;
    std::
    multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>::
    insert((multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>
            *)(local_4c + 4),(AuctionId *)local_28._M_t._M_impl._M_header._M_parent);
  }
  else if (pOperate->operation == STATE_DELETE) {
                    /* Unresolved local var: AuctionId id@[???]
                       Unresolved local var: _Rb_tree_const_iterator<Search::AuctionId>
                       find_pos@[???] */
    local_84 = *(_Base_ptr *)((int)&pOperate->auctionId + 4);
    local_88 = *(_Base_ptr *)&pOperate->auctionId;
    local_80 = (_Base_ptr)pOperate->instantPrice;
    std::bind2nd<std::equal_to<Search::AuctionId>,_Search::AuctionId>
              ((binder2nd<std::equal_to<Search::AuctionId>_> *)&local_44,&local_31,
               (AuctionId *)&local_88);
    std::
    multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>::
    end((multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>
         *)&local_30);
    std::
    multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>::
    begin((multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>
           *)&local_2c);
    __pred.value.auctionId._0_4_ = local_40;
    __pred._0_4_ = local_44;
    __pred.value.auctionId._4_4_ = local_3c;
    __pred.value.instantPrice = local_38;
    std::
    find_if<std::_Rb_tree_const_iterator<Search::AuctionId>,_std::binder2nd<std::equal_to<Search::AuctionId>_>_>
              (&local_8c,local_2c,local_30,__pred);
    std::
    multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>::
    end(&local_28);
    bVar1 = std::_Rb_tree_const_iterator<Search::AuctionId>::operator!=
                      (&local_8c,(_Rb_tree_const_iterator<Search::AuctionId> *)&local_28);
    if (bVar1) {
      std::
      multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>
      ::erase((multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>
               *)local_28._M_t._M_impl._M_header._M_parent,local_8c);
    }
  }
  return 0;
}

// Address: 0x8080190
// Name: Search::OperateByRefineLv
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:481
// Evidence: ev_eaad8bb064b50a4330a9e908fe12f2da19896200c57605f6700ef1c85fd05b4b
/* DWARF original prototype: DWORD OperateByRefineLv(Search * this, TOperate * pOperate,
   PRefineLvContainer pParent) */

DWORD __thiscall
Search::OperateByRefineLv(Search *this,TOperate *pOperate,PRefineLvContainer pParent)

{
  bool bVar1;
  map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
  *this_00;
  pair<const_unsigned_char,_Search::TRefineContainer*> *ppVar2;
  DWORD DVar3;
  _Base_ptr local_50;
  _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_> local_4c;
  BYTE local_45;
  undefined1 local_44 [12];
  pair<const_unsigned_char,_Search::TRefineContainer*> local_38;
  pair<unsigned_char,_Search::TRefineContainer*> local_30;
  map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
  local_28;
  
                    /* Unresolved local var: PLvContainer * pp_container@[???]
                       Unresolved local var: PLvContainer p_container@[???]
                       Unresolved local var: BYTE key@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>
                       pos@[???] */
  local_28._M_t._M_impl._M_header._M_color = _S_red;
  local_28._M_t._M_impl._M_header._M_parent = (_Base_ptr)0x0;
  local_45 = pOperate->refine;
  std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>::
  _Rb_tree_iterator(&local_4c);
  std::
  map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
  ::find((map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
          *)&local_50,(uchar *)pParent);
  local_4c._M_node = local_50;
  std::
  map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
  ::end((map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
         *)local_44);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>::
          operator==((_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>
                      *)local_44,&local_4c);
  if (bVar1) {
    if (pOperate->operation == STATE_DELETE) {
      return 0x13;
    }
    local_28._M_t._M_impl._M_header._M_color = (_Rb_tree_color)operator_new(4);
    if ((TLvContainer **)local_28._M_t._M_impl._M_header._M_color == (TLvContainer **)0x0) {
      return 9;
    }
    this_00 = operator_new(0x18);
                    /* try { // try from 08080254 to 08080258 has its CatchHandler @ 0808025b */
    std::
    map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
    ::map(this_00);
    *(map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
      **)local_28._M_t._M_impl._M_header._M_color = this_00;
    if (*(TLvContainer **)local_28._M_t._M_impl._M_header._M_color == (TLvContainer *)0x0) {
      return 9;
    }
    std::make_pair<BYTE&,_Search::TLvContainer*&>
              (&local_30,&local_45,(TLvContainer **)local_28._M_t._M_impl._M_header._M_color);
    std::pair<const_unsigned_char,_Search::TRefineContainer*>::
    pair<unsigned_char,_Search::TRefineContainer*>(&local_38,&local_30);
    std::
    map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
    ::insert((map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
              *)(local_44 + 4),(pair<const_unsigned_char,_Search::TRefineContainer*> *)pParent);
    std::
    map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
    ::find((map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
            *)&local_50,(uchar *)pParent);
    local_4c._M_node = local_50;
    std::
    map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
    ::end(&local_28);
    bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>::
            operator==((_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>
                        *)&local_28,&local_4c);
    if (bVar1) {
      return 0x11;
    }
  }
  ppVar2 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>::
           operator->(&local_4c);
  local_28._M_t._M_impl._M_header._M_parent = (_Base_ptr)ppVar2->second;
  DVar3 = OperateByLv(this,pOperate,(PLvContainer)local_28._M_t._M_impl._M_header._M_parent);
  if (DVar3 == 0) {
    DVar3 = 0;
  }
  else {
    DVar3 = 0x11;
  }
  return DVar3;
}

// Address: 0x8080376
// Name: Search::OperateByUpgradeLv
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:497
// Evidence: ev_0d6b08829834b45f91db07110b93376501387a5ac5f0ce327eb265ee8eb80f00
/* DWARF original prototype: DWORD OperateByUpgradeLv(Search * this, TOperate * pOperate,
   PUpgradeLvContainer pParent) */

DWORD __thiscall
Search::OperateByUpgradeLv(Search *this,TOperate *pOperate,PUpgradeLvContainer pParent)

{
  bool bVar1;
  map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
  *this_00;
  pair<const_unsigned_char,_Search::TRefineLvContainer*> *ppVar2;
  DWORD DVar3;
  _Base_ptr local_50;
  _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_> local_4c;
  BYTE local_45;
  undefined1 local_44 [12];
  pair<const_unsigned_char,_Search::TRefineLvContainer*> local_38;
  pair<unsigned_char,_Search::TUpgradeContainer*> local_30;
  map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
  local_28;
  
                    /* Unresolved local var: PRefineLvContainer * pp_container@[???]
                       Unresolved local var: PRefineLvContainer p_container@[???]
                       Unresolved local var: BYTE key@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>
                       pos@[???] */
  local_28._M_t._M_impl._M_header._M_color = _S_red;
  local_28._M_t._M_impl._M_header._M_parent = (_Base_ptr)0x0;
  local_45 = pOperate->upgrade;
  std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>::
  _Rb_tree_iterator(&local_4c);
  std::
  map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
  ::find((map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
          *)&local_50,(uchar *)pParent);
  local_4c._M_node = local_50;
  std::
  map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
  ::end((map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
         *)local_44);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>::
          operator==((_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>
                      *)local_44,&local_4c);
  if (bVar1) {
    if (pOperate->operation == STATE_DELETE) {
      return 0x13;
    }
    local_28._M_t._M_impl._M_header._M_color = (_Rb_tree_color)operator_new(4);
    if ((TRefineLvContainer **)local_28._M_t._M_impl._M_header._M_color ==
        (TRefineLvContainer **)0x0) {
      return 9;
    }
    this_00 = operator_new(0x18);
                    /* try { // try from 0808043a to 0808043e has its CatchHandler @ 08080441 */
    std::
    map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
    ::map(this_00);
    *(map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
      **)local_28._M_t._M_impl._M_header._M_color = this_00;
    if (*(TRefineLvContainer **)local_28._M_t._M_impl._M_header._M_color ==
        (TRefineLvContainer *)0x0) {
      return 9;
    }
    std::make_pair<BYTE&,_Search::TRefineLvContainer*&>
              (&local_30,&local_45,(TRefineLvContainer **)local_28._M_t._M_impl._M_header._M_color);
    std::pair<const_unsigned_char,_Search::TRefineLvContainer*>::
    pair<unsigned_char,_Search::TUpgradeContainer*>(&local_38,&local_30);
    std::
    map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
    ::insert((map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
              *)(local_44 + 4),(pair<const_unsigned_char,_Search::TRefineLvContainer*> *)pParent);
    std::
    map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
    ::find((map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
            *)&local_50,(uchar *)pParent);
    local_4c._M_node = local_50;
    std::
    map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
    ::end(&local_28);
    bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>::
            operator==((_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>
                        *)&local_28,&local_4c);
    if (bVar1) {
      return 0x11;
    }
  }
  ppVar2 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>::
           operator->(&local_4c);
  local_28._M_t._M_impl._M_header._M_parent = (_Base_ptr)ppVar2->second;
  DVar3 = OperateByRefineLv(this,pOperate,
                            (PRefineLvContainer)local_28._M_t._M_impl._M_header._M_parent);
  if (DVar3 == 0) {
    DVar3 = 0;
  }
  else {
    DVar3 = 0x11;
  }
  return DVar3;
}

// Address: 0x808055c
// Name: Search::OperateByRarityUpgrade
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:531
// Evidence: ev_8ba7bb875924dfffa2080d8897b6194a040671d929dfc19bda2c59e3e56c450a
/* DWARF original prototype: DWORD OperateByRarityUpgrade(Search * this, TOperate * pOperate,
   PRarityUpgradeContainer pParent) */

DWORD __thiscall
Search::OperateByRarityUpgrade(Search *this,TOperate *pOperate,PRarityUpgradeContainer pParent)

{
  bool bVar1;
  map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
  *this_00;
  pair<const_unsigned_char,_Search::TRefineLvContainer*> *ppVar2;
  DWORD DVar3;
  _Base_ptr local_50;
  _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_> local_4c;
  BYTE local_45;
  undefined1 local_44 [12];
  pair<const_unsigned_char,_Search::TRefineLvContainer*> local_38;
  pair<unsigned_char,_Search::TUpgradeContainer*> local_30;
  map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
  local_28;
  
                    /* Unresolved local var: PUpgradeContainer * pp_container@[???]
                       Unresolved local var: PUpgradeContainer p_container@[???]
                       Unresolved local var: BYTE key@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>
                       pos@[???] */
  local_28._M_t._M_impl._M_header._M_color = _S_red;
  local_28._M_t._M_impl._M_header._M_parent = (_Base_ptr)0x0;
  local_45 = pOperate->rarity;
  std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>::
  _Rb_tree_iterator(&local_4c);
  std::
  map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
  ::find((map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
          *)&local_50,(uchar *)pParent);
  local_4c._M_node = local_50;
  std::
  map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
  ::end((map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
         *)local_44);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>::
          operator==((_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>
                      *)local_44,&local_4c);
  if (bVar1) {
    if (pOperate->operation == STATE_DELETE) {
      return 0x13;
    }
    local_28._M_t._M_impl._M_header._M_color = (_Rb_tree_color)operator_new(4);
    if ((TRefineLvContainer **)local_28._M_t._M_impl._M_header._M_color ==
        (TRefineLvContainer **)0x0) {
      return 9;
    }
    this_00 = operator_new(0x18);
                    /* try { // try from 08080620 to 08080624 has its CatchHandler @ 08080627 */
    std::
    map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
    ::map(this_00);
    *(map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
      **)local_28._M_t._M_impl._M_header._M_color = this_00;
    if (*(TRefineLvContainer **)local_28._M_t._M_impl._M_header._M_color ==
        (TRefineLvContainer *)0x0) {
      return 9;
    }
    std::make_pair<BYTE&,_Search::TRefineLvContainer*&>
              (&local_30,&local_45,(TRefineLvContainer **)local_28._M_t._M_impl._M_header._M_color);
    std::pair<const_unsigned_char,_Search::TRefineLvContainer*>::
    pair<unsigned_char,_Search::TUpgradeContainer*>(&local_38,&local_30);
    std::
    map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
    ::insert((map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
              *)(local_44 + 4),(pair<const_unsigned_char,_Search::TRefineLvContainer*> *)pParent);
    std::
    map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
    ::find((map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
            *)&local_50,(uchar *)pParent);
    local_4c._M_node = local_50;
    std::
    map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
    ::end(&local_28);
    bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>::
            operator==((_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>
                        *)&local_28,&local_4c);
    if (bVar1) {
      return 0x10;
    }
  }
  ppVar2 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>::
           operator->(&local_4c);
  local_28._M_t._M_impl._M_header._M_parent = (_Base_ptr)ppVar2->second;
  DVar3 = OperateByUpgrade(this,pOperate,
                           (PUpgradeContainer)local_28._M_t._M_impl._M_header._M_parent);
  if (DVar3 == 0) {
    DVar3 = 0;
  }
  else {
    DVar3 = 0x10;
  }
  return DVar3;
}

// Address: 0x8080742
// Name: Search::OperateByRarityUpgradeLv
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:548
// Evidence: ev_d33bf44193a3edee3911de7342c539a5488f6f62cf7e7f964bb0413425db510d
/* DWARF original prototype: DWORD OperateByRarityUpgradeLv(Search * this, TOperate * pOperate,
   PRarityUpgradeLvContainer pParent) */

DWORD __thiscall
Search::OperateByRarityUpgradeLv(Search *this,TOperate *pOperate,PRarityUpgradeLvContainer pParent)

{
  bool bVar1;
  map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
  *this_00;
  pair<const_unsigned_char,_Search::TUpgradeLvContainer*> *ppVar2;
  DWORD DVar3;
  _Base_ptr local_50;
  _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_> local_4c;
  BYTE local_45;
  undefined1 local_44 [12];
  pair<const_unsigned_char,_Search::TUpgradeLvContainer*> local_38;
  pair<unsigned_char,_Search::TUpgradeLvContainer*> local_30;
  map<unsigned_char,_Search::TUpgradeLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>_>
  local_28;
  
                    /* Unresolved local var: PUpgradeLvContainer * pp_container@[???]
                       Unresolved local var: PUpgradeLvContainer p_container@[???]
                       Unresolved local var: BYTE key@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>
                       pos@[???] */
  local_28._M_t._M_impl._M_header._M_color = _S_red;
  local_28._M_t._M_impl._M_header._M_parent = (_Base_ptr)0x0;
  local_45 = pOperate->rarity;
  std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>::
  _Rb_tree_iterator(&local_4c);
  std::
  map<unsigned_char,_Search::TUpgradeLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>_>
  ::find((map<unsigned_char,_Search::TUpgradeLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>_>
          *)&local_50,(uchar *)pParent);
  local_4c._M_node = local_50;
  std::
  map<unsigned_char,_Search::TUpgradeLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>_>
  ::end((map<unsigned_char,_Search::TUpgradeLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>_>
         *)local_44);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>::
          operator==((_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>
                      *)local_44,&local_4c);
  if (bVar1) {
    if (pOperate->operation == STATE_DELETE) {
      return 0x13;
    }
    local_28._M_t._M_impl._M_header._M_color = (_Rb_tree_color)operator_new(4);
    if ((TUpgradeLvContainer **)local_28._M_t._M_impl._M_header._M_color ==
        (TUpgradeLvContainer **)0x0) {
      return 9;
    }
    this_00 = operator_new(0x18);
                    /* try { // try from 08080806 to 0808080a has its CatchHandler @ 0808080d */
    std::
    map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
    ::map(this_00);
    *(map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
      **)local_28._M_t._M_impl._M_header._M_color = this_00;
    if (*(TUpgradeLvContainer **)local_28._M_t._M_impl._M_header._M_color ==
        (TUpgradeLvContainer *)0x0) {
      return 9;
    }
    std::make_pair<BYTE&,_Search::TUpgradeLvContainer*&>
              (&local_30,&local_45,(TUpgradeLvContainer **)local_28._M_t._M_impl._M_header._M_color)
    ;
    std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>::
    pair<unsigned_char,_Search::TUpgradeLvContainer*>(&local_38,&local_30);
    std::
    map<unsigned_char,_Search::TUpgradeLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>_>
    ::insert((map<unsigned_char,_Search::TUpgradeLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>_>
              *)(local_44 + 4),(pair<const_unsigned_char,_Search::TUpgradeLvContainer*> *)pParent);
    std::
    map<unsigned_char,_Search::TUpgradeLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>_>
    ::find((map<unsigned_char,_Search::TUpgradeLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>_>
            *)&local_50,(uchar *)pParent);
    local_4c._M_node = local_50;
    std::
    map<unsigned_char,_Search::TUpgradeLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>_>
    ::end(&local_28);
    bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>::
            operator==((_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>
                        *)&local_28,&local_4c);
    if (bVar1) {
      return 0xf;
    }
  }
  ppVar2 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>::
           operator->(&local_4c);
  local_28._M_t._M_impl._M_header._M_parent = (_Base_ptr)ppVar2->second;
  DVar3 = OperateByUpgradeLv(this,pOperate,
                             (PUpgradeLvContainer)local_28._M_t._M_impl._M_header._M_parent);
  if (DVar3 == 0) {
    DVar3 = 0;
  }
  else {
    DVar3 = 0xf;
  }
  return DVar3;
}

// Address: 0x8080928
// Name: Search::OperateByCategoryUpgrade
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:571
// Evidence: ev_a857f551b5a31af13b2a046556cfda994f8cba480c0e72d5fa7dd38441e472b2
/* DWARF original prototype: DWORD OperateByCategoryUpgrade(Search * this, TOperate * pOperate,
   PCategoryUpgradeContainer pParent) */

DWORD __thiscall
Search::OperateByCategoryUpgrade(Search *this,TOperate *pOperate,PCategoryUpgradeContainer pParent)

{
  bool bVar1;
  map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
  *this_00;
  pair<const_short_unsigned_int,_Search::TUpgradeContainer*> *ppVar2;
  DWORD DVar3;
  _Base_ptr local_50;
  _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_> local_4c;
  WORD local_46;
  undefined1 local_44 [12];
  pair<const_short_unsigned_int,_Search::TUpgradeContainer*> local_38;
  pair<short_unsigned_int,_Search::TUpgradeContainer*> local_30;
  map<short_unsigned_int,_Search::TUpgradeContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>_>
  local_28;
  
                    /* Unresolved local var: PUpgradeContainer * pp_container@[???]
                       Unresolved local var: PUpgradeContainer p_container@[???]
                       Unresolved local var: WORD key@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>
                       pos@[???] */
  local_28._M_t._M_impl._M_header._M_color = _S_red;
  local_28._M_t._M_impl._M_header._M_parent = (_Base_ptr)0x0;
  local_46 = pOperate->category;
  std::_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>::
  _Rb_tree_iterator(&local_4c);
  std::
  map<short_unsigned_int,_Search::TUpgradeContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>_>
  ::find((map<short_unsigned_int,_Search::TUpgradeContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>_>
          *)&local_50,(ushort *)pParent);
  local_4c._M_node = local_50;
  std::
  map<short_unsigned_int,_Search::TUpgradeContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>_>
  ::end((map<short_unsigned_int,_Search::TUpgradeContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>_>
         *)local_44);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>::
          operator==((_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>
                      *)local_44,&local_4c);
  if (bVar1) {
    if (pOperate->operation == STATE_DELETE) {
      return 0x13;
    }
    local_28._M_t._M_impl._M_header._M_color = (_Rb_tree_color)operator_new(4);
    if ((TUpgradeContainer **)local_28._M_t._M_impl._M_header._M_color == (TUpgradeContainer **)0x0)
    {
      return 9;
    }
    this_00 = operator_new(0x18);
                    /* try { // try from 080809ed to 080809f1 has its CatchHandler @ 080809f4 */
    std::
    map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
    ::map(this_00);
    *(map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
      **)local_28._M_t._M_impl._M_header._M_color = this_00;
    if (*(TUpgradeContainer **)local_28._M_t._M_impl._M_header._M_color == (TUpgradeContainer *)0x0)
    {
      return 9;
    }
    std::make_pair<WORD&,_Search::TUpgradeContainer*&>
              (&local_30,&local_46,(TUpgradeContainer **)local_28._M_t._M_impl._M_header._M_color);
    std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>::
    pair<short_unsigned_int,_Search::TUpgradeContainer*>(&local_38,&local_30);
    std::
    map<short_unsigned_int,_Search::TUpgradeContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>_>
    ::insert((map<short_unsigned_int,_Search::TUpgradeContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>_>
              *)(local_44 + 4),(pair<const_short_unsigned_int,_Search::TUpgradeContainer*> *)pParent
            );
    std::
    map<short_unsigned_int,_Search::TUpgradeContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>_>
    ::find((map<short_unsigned_int,_Search::TUpgradeContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>_>
            *)&local_50,(ushort *)pParent);
    local_4c._M_node = local_50;
    std::
    map<short_unsigned_int,_Search::TUpgradeContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>_>
    ::end(&local_28);
    bVar1 = std::_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>
            ::operator==((_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>
                          *)&local_28,&local_4c);
    if (bVar1) {
      return 0x12;
    }
  }
  ppVar2 = std::_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>
           ::operator->(&local_4c);
  local_28._M_t._M_impl._M_header._M_parent = (_Base_ptr)ppVar2->second;
  DVar3 = OperateByUpgrade(this,pOperate,
                           (PUpgradeContainer)local_28._M_t._M_impl._M_header._M_parent);
  if (DVar3 == 0) {
    DVar3 = 0;
  }
  else {
    DVar3 = 0x12;
  }
  return DVar3;
}

// Address: 0x8080b0e
// Name: Search::OperateByCategoryUpgradeLv
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:588
// Evidence: ev_3d6d3726d9393f3e28e57711996ac49e6385a1ae43ede7f72ddd3a5a20f27568
/* DWARF original prototype: DWORD OperateByCategoryUpgradeLv(Search * this, TOperate * pOperate,
   PCategoryUpgradeLvContainer pParent) */

DWORD __thiscall
Search::OperateByCategoryUpgradeLv
          (Search *this,TOperate *pOperate,PCategoryUpgradeLvContainer pParent)

{
  bool bVar1;
  map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
  *this_00;
  pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*> *ppVar2;
  DWORD DVar3;
  _Base_ptr local_50;
  _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_> local_4c;
  WORD local_46;
  undefined1 local_44 [12];
  pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*> local_38;
  pair<short_unsigned_int,_Search::TUpgradeLvContainer*> local_30;
  map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
  local_28;
  
                    /* Unresolved local var: PUpgradeLvContainer * pp_container@[???]
                       Unresolved local var: PUpgradeLvContainer p_container@[???]
                       Unresolved local var: WORD key@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>
                       pos@[???] */
  local_28._M_t._M_impl._M_header._M_color = _S_red;
  local_28._M_t._M_impl._M_header._M_parent = (_Base_ptr)0x0;
  local_46 = pOperate->category;
  std::_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>::
  _Rb_tree_iterator(&local_4c);
  std::
  map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
  ::find((map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
          *)&local_50,(ushort *)pParent);
  local_4c._M_node = local_50;
  std::
  map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
  ::end((map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
         *)local_44);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>
          ::operator==((_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>
                        *)local_44,&local_4c);
  if (bVar1) {
    if (pOperate->operation == STATE_DELETE) {
      return 0x13;
    }
    local_28._M_t._M_impl._M_header._M_color = (_Rb_tree_color)operator_new(4);
    if ((TUpgradeLvContainer **)local_28._M_t._M_impl._M_header._M_color ==
        (TUpgradeLvContainer **)0x0) {
      return 9;
    }
    this_00 = operator_new(0x18);
                    /* try { // try from 08080bd3 to 08080bd7 has its CatchHandler @ 08080bda */
    std::
    map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
    ::map(this_00);
    *(map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
      **)local_28._M_t._M_impl._M_header._M_color = this_00;
    if (*(TUpgradeLvContainer **)local_28._M_t._M_impl._M_header._M_color ==
        (TUpgradeLvContainer *)0x0) {
      return 9;
    }
    std::make_pair<WORD&,_Search::TUpgradeLvContainer*&>
              (&local_30,&local_46,(TUpgradeLvContainer **)local_28._M_t._M_impl._M_header._M_color)
    ;
    std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>::
    pair<short_unsigned_int,_Search::TUpgradeLvContainer*>(&local_38,&local_30);
    std::
    map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
    ::insert((map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
              *)(local_44 + 4),
             (pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*> *)pParent);
    std::
    map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
    ::find((map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
            *)&local_50,(ushort *)pParent);
    local_4c._M_node = local_50;
    std::
    map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
    ::end(&local_28);
    bVar1 = std::
            _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>::
            operator==((_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>
                        *)&local_28,&local_4c);
    if (bVar1) {
      return 0x11;
    }
  }
  ppVar2 = std::
           _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>::
           operator->(&local_4c);
  local_28._M_t._M_impl._M_header._M_parent = (_Base_ptr)ppVar2->second;
  DVar3 = OperateByUpgradeLv(this,pOperate,
                             (PUpgradeLvContainer)local_28._M_t._M_impl._M_header._M_parent);
  if (DVar3 == 0) {
    DVar3 = 0;
  }
  else {
    DVar3 = 0x11;
  }
  return DVar3;
}

// Address: 0x8080cf4
// Name: Search::OperateByCategoryRarityUpgrade
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:605
// Evidence: ev_65a6b1914f3782585618d0f310a3f103d821be6db80dca56459181bd4cfaa694
/* DWARF original prototype: DWORD OperateByCategoryRarityUpgrade(Search * this, TOperate *
   pOperate, PCategoryRarityUpgradeContainer pParent) */

DWORD __thiscall
Search::OperateByCategoryRarityUpgrade
          (Search *this,TOperate *pOperate,PCategoryRarityUpgradeContainer pParent)

{
  bool bVar1;
  map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
  *this_00;
  pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*> *ppVar2;
  DWORD DVar3;
  _Base_ptr local_50;
  _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_> local_4c;
  WORD local_46;
  undefined1 local_44 [12];
  pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*> local_38;
  pair<short_unsigned_int,_Search::TUpgradeLvContainer*> local_30;
  map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
  local_28;
  
                    /* Unresolved local var: PRarityUpgradeContainer * pp_container@[???]
                       Unresolved local var: PRarityUpgradeContainer p_container@[???]
                       Unresolved local var: WORD key@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>
                       pos@[???] */
  local_28._M_t._M_impl._M_header._M_color = _S_red;
  local_28._M_t._M_impl._M_header._M_parent = (_Base_ptr)0x0;
  local_46 = pOperate->category;
  std::_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>::
  _Rb_tree_iterator(&local_4c);
  std::
  map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
  ::find((map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
          *)&local_50,(ushort *)pParent);
  local_4c._M_node = local_50;
  std::
  map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
  ::end((map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
         *)local_44);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>
          ::operator==((_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>
                        *)local_44,&local_4c);
  if (bVar1) {
    if (pOperate->operation == STATE_DELETE) {
      return 0x13;
    }
    local_28._M_t._M_impl._M_header._M_color = (_Rb_tree_color)operator_new(4);
    if ((TUpgradeLvContainer **)local_28._M_t._M_impl._M_header._M_color ==
        (TUpgradeLvContainer **)0x0) {
      return 9;
    }
    this_00 = operator_new(0x18);
                    /* try { // try from 08080db9 to 08080dbd has its CatchHandler @ 08080dc0 */
    std::
    map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
    ::map(this_00);
    *(map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
      **)local_28._M_t._M_impl._M_header._M_color = this_00;
    if (*(TUpgradeLvContainer **)local_28._M_t._M_impl._M_header._M_color ==
        (TUpgradeLvContainer *)0x0) {
      return 9;
    }
    std::make_pair<WORD&,_Search::TUpgradeLvContainer*&>
              (&local_30,&local_46,(TUpgradeLvContainer **)local_28._M_t._M_impl._M_header._M_color)
    ;
    std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>::
    pair<short_unsigned_int,_Search::TUpgradeLvContainer*>(&local_38,&local_30);
    std::
    map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
    ::insert((map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
              *)(local_44 + 4),
             (pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*> *)pParent);
    std::
    map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
    ::find((map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
            *)&local_50,(ushort *)pParent);
    local_4c._M_node = local_50;
    std::
    map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
    ::end(&local_28);
    bVar1 = std::
            _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>::
            operator==((_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>
                        *)&local_28,&local_4c);
    if (bVar1) {
      return 0x10;
    }
  }
  ppVar2 = std::
           _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>::
           operator->(&local_4c);
  local_28._M_t._M_impl._M_header._M_parent = (_Base_ptr)ppVar2->second;
  DVar3 = OperateByRarityUpgrade
                    (this,pOperate,
                     (PRarityUpgradeContainer)local_28._M_t._M_impl._M_header._M_parent);
  if (DVar3 == 0) {
    DVar3 = 0;
  }
  else {
    DVar3 = 0x10;
  }
  return DVar3;
}

// Address: 0x8080eda
// Name: Search::OperateByCategoryRarityUpgradeLv
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:622
// Evidence: ev_41fb0d7b042789ce552b00b3ffe74663d7738c8c431834a5fe54a408d21bf658
/* DWARF original prototype: DWORD OperateByCategoryRarityUpgradeLv(Search * this, TOperate *
   pOperate, PCategoryRarityUpgradeLvContainer pParent) */

DWORD __thiscall
Search::OperateByCategoryRarityUpgradeLv
          (Search *this,TOperate *pOperate,PCategoryRarityUpgradeLvContainer pParent)

{
  bool bVar1;
  map<unsigned_char,_Search::TUpgradeLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>_>
  *this_00;
  pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*> *ppVar2;
  DWORD DVar3;
  _Base_ptr local_50;
  _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>
  local_4c;
  WORD local_46;
  undefined1 local_44 [12];
  pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*> local_38;
  pair<short_unsigned_int,_Search::TRarityUpgradeLvContainer*> local_30;
  map<short_unsigned_int,_Search::TRarityUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>_>
  local_28;
  
                    /* Unresolved local var: PRarityUpgradeLvContainer * pp_container@[???]
                       Unresolved local var: PRarityUpgradeLvContainer p_container@[???]
                       Unresolved local var: WORD key@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>
                       pos@[???] */
  local_28._M_t._M_impl._M_header._M_color = _S_red;
  local_28._M_t._M_impl._M_header._M_parent = (_Base_ptr)0x0;
  local_46 = pOperate->category;
  std::_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>::
  _Rb_tree_iterator(&local_4c);
  std::
  map<short_unsigned_int,_Search::TRarityUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>_>
  ::find((map<short_unsigned_int,_Search::TRarityUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>_>
          *)&local_50,(ushort *)pParent);
  local_4c._M_node = local_50;
  std::
  map<short_unsigned_int,_Search::TRarityUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>_>
  ::end((map<short_unsigned_int,_Search::TRarityUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>_>
         *)local_44);
  bVar1 = std::
          _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>
          ::operator==((_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>
                        *)local_44,&local_4c);
  if (bVar1) {
    if (pOperate->operation == STATE_DELETE) {
      return 0x13;
    }
    local_28._M_t._M_impl._M_header._M_color = (_Rb_tree_color)operator_new(4);
    if ((TRarityUpgradeLvContainer **)local_28._M_t._M_impl._M_header._M_color ==
        (TRarityUpgradeLvContainer **)0x0) {
      return 9;
    }
    this_00 = operator_new(0x18);
                    /* try { // try from 08080f9f to 08080fa3 has its CatchHandler @ 08080fa6 */
    std::
    map<unsigned_char,_Search::TUpgradeLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>_>
    ::map(this_00);
    *(map<unsigned_char,_Search::TUpgradeLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>_>
      **)local_28._M_t._M_impl._M_header._M_color = this_00;
    if (*(TRarityUpgradeLvContainer **)local_28._M_t._M_impl._M_header._M_color ==
        (TRarityUpgradeLvContainer *)0x0) {
      return 9;
    }
    std::make_pair<WORD&,_Search::TRarityUpgradeLvContainer*&>
              (&local_30,&local_46,
               (TRarityUpgradeLvContainer **)local_28._M_t._M_impl._M_header._M_color);
    std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>::
    pair<short_unsigned_int,_Search::TRarityUpgradeLvContainer*>(&local_38,&local_30);
    std::
    map<short_unsigned_int,_Search::TRarityUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>_>
    ::insert((map<short_unsigned_int,_Search::TRarityUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>_>
              *)(local_44 + 4),
             (pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*> *)pParent);
    std::
    map<short_unsigned_int,_Search::TRarityUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>_>
    ::find((map<short_unsigned_int,_Search::TRarityUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>_>
            *)&local_50,(ushort *)pParent);
    local_4c._M_node = local_50;
    std::
    map<short_unsigned_int,_Search::TRarityUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>_>
    ::end(&local_28);
    bVar1 = std::
            _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>
            ::operator==((_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>
                          *)&local_28,&local_4c);
    if (bVar1) {
      return 0xf;
    }
  }
  ppVar2 = std::
           _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>
           ::operator->(&local_4c);
  local_28._M_t._M_impl._M_header._M_parent = (_Base_ptr)ppVar2->second;
  DVar3 = OperateByRarityUpgradeLv
                    (this,pOperate,
                     (PRarityUpgradeLvContainer)local_28._M_t._M_impl._M_header._M_parent);
  if (DVar3 == 0) {
    DVar3 = 0;
  }
  else {
    DVar3 = 0xf;
  }
  return DVar3;
}

// Address: 0x80810c0
// Name: Search::IsAlternativeAvater
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:648
// Evidence: ev_71445d6fd45db6c65cd575d38a3f62f41b04d2de63bc5b43a5d9b8e47f1c419c
/* DWARF original prototype: bool IsAlternativeAvater(Search * this, int category) */

bool __thiscall Search::IsAlternativeAvater(Search *this,int category)

{
  bool bVar1;
  
  if (((category < 0x59d9) || (0x5d03 < category)) && ((category < 0x61a9 || (0x64d3 < category))))
  {
    bVar1 = false;
  }
  else {
    bVar1 = true;
  }
  return bVar1;
}

// Address: 0x80810f6
// Name: Search::SetOperateParameter
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:668
// Evidence: ev_1feb7a08b10731d8c6c7b4eaea5fb0b717ec8b9f9b489e9f74a5098f8f1dd133
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: DWORD SetOperateParameter(Search * this, TOperate * pOperate, ulong
   itemId, BYTE upgrade, __int64 auctionId, STItemInfo * pItemInfo, STATE_SEARCH_MODULE_OPERATION
   operation, bool hasSocket, int instantPrice, BYTE refine) */

DWORD __thiscall
Search::SetOperateParameter
          (Search *this,TOperate *pOperate,ulong itemId,BYTE upgrade,__int64 auctionId,
          STItemInfo *pItemInfo,STATE_SEARCH_MODULE_OPERATION operation,bool hasSocket,
          int instantPrice,BYTE refine)

{
  ushort uVar1;
  ushort uVar2;
  undefined4 uVar3;
  __int64 _Var4;
  bool bVar5;
  short sVar6;
  WORD WVar7;
  DWORD DVar8;
  TraceLog *this_00;
  
  if (pItemInfo == (STItemInfo *)0x0) {
    DVar8 = 0x27;
  }
  else {
    bVar5 = IsValidCategory(this,pItemInfo->category_,operation);
    if (bVar5) {
      bVar5 = IsSpecificRarity(this,(BYTE)pItemInfo->rarity_);
      if (bVar5) {
        bVar5 = IsValidUpgrade(this,upgrade);
        if (bVar5) {
          bVar5 = IsValidRefine(this,refine);
          if (bVar5) {
            if (pItemInfo->nOriginalUsableLevel_ < 0x47) {
              pOperate->itemId = itemId;
              pOperate->category = pItemInfo->category_;
              bVar5 = IsAlternativeAvater(this,(uint)pOperate->category);
              if (bVar5) {
                    /* Unresolved local var: WORD gap@[???]
                       Unresolved local var: WORD category_before_convert@[???] */
                uVar1 = pOperate->category;
                if (pOperate->category < 25000) {
                  sVar6 = pOperate->category + 0xa628;
                }
                else {
                  sVar6 = pOperate->category + 0x9e58;
                }
                if (hasSocket) {
                  if (pOperate->category < 25000) {
                    WVar7 = sVar6 + 19000;
                  }
                  else {
                    WVar7 = sVar6 + 21000;
                  }
                  pOperate->category = WVar7;
                }
                else {
                  if (pOperate->category < 25000) {
                    WVar7 = sVar6 + 15000;
                  }
                  else {
                    WVar7 = sVar6 + 17000;
                  }
                  pOperate->category = WVar7;
                }
                uVar2 = pOperate->category;
                _Var4 = pOperate->auctionId;
                uVar3 = *(undefined4 *)((int)&pOperate->auctionId + 4);
                this_00 = nsl::G_TraceLog();
                nsl::TraceLog::sysLog
                          (this_00,5,
                           "category converted(auction Id:%llu, has socket:%d), before:%d, after:%d"
                           ,(int)_Var4,uVar3,(uint)hasSocket,(uint)uVar1,(uint)uVar2);
              }
              pOperate->rarity = (BYTE)pItemInfo->rarity_;
              pOperate->upgrade = upgrade;
              pOperate->lv = (BYTE)pItemInfo->nOriginalUsableLevel_;
              pOperate->auctionId = auctionId;
              pOperate->operation = operation;
              pOperate->instantPrice = instantPrice;
              pOperate->refine = refine;
              DVar8 = 0;
            }
            else {
              DVar8 = 0x1b;
            }
          }
          else {
            DVar8 = 0x33;
          }
        }
        else {
          DVar8 = 0x1c;
        }
      }
      else {
        DVar8 = 0x1a;
      }
    }
    else {
      DVar8 = 0x19;
    }
  }
  return DVar8;
}

// Address: 0x808135a
// Name: Search::Insert
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:817
// Evidence: ev_d4e82a404937e9af73363569fa74a28367f9c82f75c68d9e9dd6dbe14abbb0d1
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: DWORD Insert(Search * this, ulong itemId, BYTE upgrade, __int64
   auctionId, bool hasSocket, int instantPrice, BYTE refine) */

DWORD __thiscall
Search::Insert(Search *this,ulong itemId,BYTE upgrade,__int64 auctionId,bool hasSocket,
              int instantPrice,BYTE refine)

{
  STItemInfo *pItemInfo;
  DWORD DVar1;
  
                    /* Unresolved local var: int result@[???] */
  pItemInfo = Auction::GetItemInfo(this->mpAuction,itemId);
  DVar1 = SetOperateParameter(this,Insert::lexical_block_0::p_parameter,itemId,upgrade,auctionId,
                              pItemInfo,STATE_INSERT,hasSocket,instantPrice,refine);
  if (DVar1 == 0) {
    DVar1 = OperateByItemIdUpgrade
                      (this,Insert::lexical_block_0::p_parameter,&this->mItemIdUpgradeContainer);
    if (DVar1 == 0) {
      DVar1 = OperateByCategoryRarityUpgradeLv
                        (this,Insert::lexical_block_0::p_parameter,
                         &this->mCategoryRarityUpgradeLvContainer);
      if (DVar1 == 0) {
        DVar1 = OperateByCategoryRarityUpgrade
                          (this,Insert::lexical_block_0::p_parameter,
                           &this->mCategoryRarityUpgradeContainer);
        if (DVar1 == 0) {
          DVar1 = OperateByCategoryUpgradeLv
                            (this,Insert::lexical_block_0::p_parameter,
                             &this->mCategoryUpgradeLvContainer);
          if (DVar1 == 0) {
            DVar1 = OperateByCategoryUpgrade
                              (this,Insert::lexical_block_0::p_parameter,
                               &this->mCategoryUpgradeContainer);
            if (DVar1 != 0) {
              Insert::lexical_block_0::p_parameter->operation = STATE_DELETE;
              OperateByItemIdUpgrade
                        (this,Insert::lexical_block_0::p_parameter,&this->mItemIdUpgradeContainer);
              OperateByCategoryRarityUpgradeLv
                        (this,Insert::lexical_block_0::p_parameter,
                         &this->mCategoryRarityUpgradeLvContainer);
              OperateByCategoryRarityUpgrade
                        (this,Insert::lexical_block_0::p_parameter,
                         &this->mCategoryRarityUpgradeContainer);
              OperateByCategoryUpgradeLv
                        (this,Insert::lexical_block_0::p_parameter,
                         &this->mCategoryUpgradeLvContainer);
              OperateByCategoryUpgrade
                        (this,Insert::lexical_block_0::p_parameter,&this->mCategoryUpgradeContainer)
              ;
            }
          }
          else {
            Insert::lexical_block_0::p_parameter->operation = STATE_DELETE;
            OperateByItemIdUpgrade
                      (this,Insert::lexical_block_0::p_parameter,&this->mItemIdUpgradeContainer);
            OperateByCategoryRarityUpgradeLv
                      (this,Insert::lexical_block_0::p_parameter,
                       &this->mCategoryRarityUpgradeLvContainer);
            OperateByCategoryRarityUpgrade
                      (this,Insert::lexical_block_0::p_parameter,
                       &this->mCategoryRarityUpgradeContainer);
            OperateByCategoryUpgradeLv
                      (this,Insert::lexical_block_0::p_parameter,&this->mCategoryUpgradeLvContainer)
            ;
          }
        }
        else {
          Insert::lexical_block_0::p_parameter->operation = STATE_DELETE;
          OperateByItemIdUpgrade
                    (this,Insert::lexical_block_0::p_parameter,&this->mItemIdUpgradeContainer);
          OperateByCategoryRarityUpgradeLv
                    (this,Insert::lexical_block_0::p_parameter,
                     &this->mCategoryRarityUpgradeLvContainer);
          OperateByCategoryRarityUpgrade
                    (this,Insert::lexical_block_0::p_parameter,
                     &this->mCategoryRarityUpgradeContainer);
        }
      }
      else {
        Insert::lexical_block_0::p_parameter->operation = STATE_DELETE;
        OperateByItemIdUpgrade
                  (this,Insert::lexical_block_0::p_parameter,&this->mItemIdUpgradeContainer);
        OperateByCategoryRarityUpgradeLv
                  (this,Insert::lexical_block_0::p_parameter,
                   &this->mCategoryRarityUpgradeLvContainer);
      }
    }
    else {
      Insert::lexical_block_0::p_parameter->operation = STATE_DELETE;
      OperateByItemIdUpgrade
                (this,Insert::lexical_block_0::p_parameter,&this->mItemIdUpgradeContainer);
    }
  }
  return DVar1;
}

// Address: 0x80816fc
// Name: Search::IsFindEnough
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:895
// Evidence: ev_8295c6b61ec1fc55b2e690a0d6e83df9bfe45347c0d72b11691772cc9c4f53a9
/* DWARF original prototype: bool IsFindEnough(Search * this, TSearchResult * pSearchResult) */

bool __thiscall Search::IsFindEnough(Search *this,TSearchResult *pSearchResult)

{
  return 0x3b < pSearchResult->numberOfFound;
}

// Address: 0x8081710
// Name: Search::IsRequireStopSearch
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:904
// Evidence: ev_f8dd387efd225815f7d6a13780b6325b893f2829fe76a4caa5b235d1e027df31
/* DWARF original prototype: bool IsRequireStopSearch(Search * this, TSearchResult * pSearchResult)
    */

bool __thiscall Search::IsRequireStopSearch(Search *this,TSearchResult *pSearchResult)

{
  bool bVar1;
  
  bVar1 = IsFindEnough(this,pSearchResult);
  if ((bVar1) &&
     ((pSearchResult->isFirstSearch != true ||
      ((pSearchResult->isFirstSearch != false && (9999 < pSearchResult->totalNumberOfFound)))))) {
    bVar1 = true;
  }
  else {
    bVar1 = false;
  }
  return bVar1;
}

// Address: 0x8081760
// Name: Search::GetAuctionItemInfo
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:936
// Evidence: ev_4535ba6c91aff02aa121e8943d6b71f5059c1ab4e17228f7cf51d3710637b8eb
/* DWARF original prototype: DWORD GetAuctionItemInfo(Search * this, __int64 auctionId, ROI_Category
   * _roi_search_category, AuctionItemInfo * pAuctionItemInfo) */

DWORD __thiscall
Search::GetAuctionItemInfo
          (Search *this,__int64 auctionId,ROI_Category *_roi_search_category,
          AuctionItemInfo *pAuctionItemInfo)

{
  char cVar1;
  bool bVar2;
  uchar uVar3;
  uchar itemUpgradeValue;
  ushort uVar4;
  pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*> *ppVar5;
  ulong itemId;
  char *__src;
  ROI_AverageKey local_4c;
  undefined1 local_34 [8];
  AuctionDictionaryData *local_2c;
  AuctionDictionary *local_28;
  _Base_ptr local_24;
  size_t local_20;
  
                    /* Unresolved local var: AuctionDictionaryData * p_auction_dictionary_data@[???]
                       Unresolved local var: AuctionDictionary * p_auction_dictionary@[???]
                       Unresolved local var: int result@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                       iter@[???]
                       Unresolved local var: ROI_AverageKey _roi_average_key@[???] */
  local_28 = &this->mpAuction->mAuctionDic;
  memset(pAuctionItemInfo,0,0x89);
  std::
  map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
  ::find((map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
          *)local_34,(ulonglong *)&local_28->mAuctionDicTable);
  std::
  map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
  ::end((map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
         *)(local_34 + 4));
  bVar2 = std::
          _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
          ::operator!=((_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                        *)local_34,
                       (_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                        *)(local_34 + 4));
  if (bVar2) {
    ppVar5 = std::
             _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
             ::operator->((_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                           *)local_34);
    local_2c = ppVar5->second;
    if (local_2c == (AuctionDictionaryData *)0x0) {
      local_24 = (_Base_ptr)0x24;
    }
    else {
      bVar2 = ROI_Category::isEmpty(_roi_search_category);
      if ((bVar2) ||
         (bVar2 = ROI_Category::isMatching(&local_2c->_reg_roi_category_key,_roi_search_category),
         bVar2)) {
        pAuctionItemInfo->auction_id = auctionId;
        pAuctionItemInfo->price = local_2c->price;
        pAuctionItemInfo->instant_price = local_2c->instant_price;
        ROI_AverageKey::ROI_AverageKey(&local_4c);
        local_4c.baseItem_index = DnfItemInfo::GetItemId(&local_2c->item_info);
        local_4c.option_category.field_0._high_category_key._0_4_ =
             *(undefined4 *)&(local_2c->_reg_roi_category_key).field_0;
        local_4c.option_category.field_0._high_category_key._4_4_ =
             *(undefined4 *)((int)&(local_2c->_reg_roi_category_key).field_0 + 4);
        local_4c.option_category.field_1 = (local_2c->_reg_roi_category_key).field_1;
                    /* Unresolved local var: int i@[???] */
        for (local_20 = 0; (int)local_20 < 3; local_20 = local_20 + 1) {
          *(ushort *)((int)&local_4c.baseItem_index + (local_20 + 8) * 2) =
               (ushort)(local_2c->item_info).random_option_.option_[local_20].option_index_;
        }
        std::sort<short_int*>
                  ((short *)&local_4c.field_2.option_index_key,(short *)((int)&local_4c.field_2 + 6)
                  );
        uVar3 = UpgradeSeparateInfo::GetUpgradeSeparate(&(local_2c->item_info).separate_info);
        itemUpgradeValue = DnfItemInfo::GetUpgradeValue(&local_2c->item_info);
        itemId = DnfItemInfo::GetItemId(&local_2c->item_info);
        local_24 = (_Base_ptr)
                   AveragePriceDictionary::GetItemAveragePrice
                             (&local_28->mAvrgPriceDic,itemId,itemUpgradeValue,&local_4c,uVar3,
                              &pAuctionItemInfo->average_price);
        if (local_24 == (_Base_ptr)0x0) {
          __src = AuctionDictionary::getCharacterName(local_28,local_2c->owner_id);
          strncpy(pAuctionItemInfo->owner_name,__src,0xc);
          uVar3 = AuctionDictionary::getExpiringTime(local_28,local_2c->expire_time,0);
          pAuctionItemInfo->expire_time = uVar3;
          *(undefined4 *)&pAuctionItemInfo->item_info = *(undefined4 *)&local_2c->item_info;
          *(undefined4 *)((int)&(pAuctionItemInfo->item_info).item_id + 3) =
               *(undefined4 *)((int)&(local_2c->item_info).item_id + 3);
          *(undefined4 *)((int)&(pAuctionItemInfo->item_info).add_info + 2) =
               *(undefined4 *)((int)&(local_2c->item_info).add_info + 2);
          (pAuctionItemInfo->item_info).extendInfo = (local_2c->item_info).extendInfo;
          uVar4 = (local_2c->item_info).abilityValue_;
          cVar1 = (local_2c->item_info).guid_.data_[0];
          (pAuctionItemInfo->item_info).abilityType_ = (local_2c->item_info).abilityType_;
          (pAuctionItemInfo->item_info).abilityValue_ = uVar4;
          (pAuctionItemInfo->item_info).guid_.data_[0] = cVar1;
          *(undefined4 *)((pAuctionItemInfo->item_info).guid_.data_ + 1) =
               *(undefined4 *)((local_2c->item_info).guid_.data_ + 1);
          *(undefined4 *)((pAuctionItemInfo->item_info).guid_.data_ + 5) =
               *(undefined4 *)((local_2c->item_info).guid_.data_ + 5);
          *(undefined4 *)((pAuctionItemInfo->item_info).guid_.data_ + 9) =
               *(undefined4 *)((local_2c->item_info).guid_.data_ + 9);
          *(undefined4 *)((pAuctionItemInfo->item_info).random_option_.option_ + 1) =
               *(undefined4 *)((local_2c->item_info).random_option_.option_ + 1);
          *(undefined4 *)&(pAuctionItemInfo->item_info).random_option_.option_[2].first_value_ =
               *(undefined4 *)&(local_2c->item_info).random_option_.option_[2].first_value_;
          *(undefined4 *)&(pAuctionItemInfo->item_info).random_option_.modify_option_.first_value_ =
               *(undefined4 *)&(local_2c->item_info).random_option_.modify_option_.first_value_;
          (pAuctionItemInfo->item_info).reserved_capacity.reserved_1[0] =
               (local_2c->item_info).reserved_capacity.reserved_1[0];
          (pAuctionItemInfo->item_info).reserved_capacity.reserved_1[1] =
               (local_2c->item_info).reserved_capacity.reserved_1[1];
          (pAuctionItemInfo->item_info).reserved_capacity.reserved_2 =
               (local_2c->item_info).reserved_capacity.reserved_2;
          pAuctionItemInfo->black_point = local_2c->black_point;
          pAuctionItemInfo->unit_price = local_2c->unit_price;
          uVar3 = DnfItemInfo::getAbilityType(&local_2c->item_info);
          (pAuctionItemInfo->item_info).abilityType_ = uVar3;
          uVar4 = DnfItemInfo::getAbilityValue(&local_2c->item_info);
          (pAuctionItemInfo->item_info).abilityValue_ = uVar4;
          local_24 = (_Base_ptr)0x0;
        }
      }
      else {
        local_24 = (_Base_ptr)0x24;
      }
    }
  }
  else {
    local_24 = (_Base_ptr)0x24;
  }
  return (DWORD)local_24;
}

// Address: 0x8081a6c
// Name: Search::IsCategoryHasSocket
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1022
// Evidence: ev_998d902578e0c0afb29df2583ed00696c32bf9e3e7560f57fbfcb5cf03616ad2
/* DWARF original prototype: bool IsCategoryHasSocket(Search * this, int category) */

bool __thiscall Search::IsCategoryHasSocket(Search *this,int category)

{
  bool bVar1;
  
  if (((category < 19000) || (0x4d63 < category)) && ((category < 21000 || (0x5533 < category)))) {
    bVar1 = false;
  }
  else {
    bVar1 = true;
  }
  return bVar1;
}

// Address: 0x8081aa2
// Name: Search::SetSearchResult
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1046
// Evidence: ev_35b6d44470ef4924ecfe716763ae01f2b89df2365bd991ea728f868d2c8ced04
/* DWARF original prototype: DWORD SetSearchResult(Search * this, TSearchResult * pSearchResult,
   PAuctionIdContainer pContainer) */

DWORD __thiscall
Search::SetSearchResult(Search *this,TSearchResult *pSearchResult,PAuctionIdContainer pContainer)

{
  uint uVar1;
  bool bVar2;
  size_t sVar3;
  AuctionId *pAVar4;
  _Const_Base_ptr local_20;
  _Rb_tree_const_iterator<Search::AuctionId> local_1c;
  _Rb_tree_const_iterator<Search::AuctionId> local_18;
  _Base_ptr local_14;
  AuctionItemInfo *local_10;
  
                    /* Unresolved local var: int result@[???]
                       Unresolved local var: _Rb_tree_const_iterator<Search::AuctionId> i@[???]
                       Unresolved local var: AuctionItemInfo * pAuctionItemInfo@[???] */
  std::_Rb_tree_const_iterator<Search::AuctionId>::_Rb_tree_const_iterator(&local_1c);
  if (pContainer != (PAuctionIdContainer)0x0) {
    if (pSearchResult->isFirstSearch != false) {
      uVar1 = pSearchResult->totalNumberOfFound;
      sVar3 = std::
              multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>
              ::size(pContainer);
      pSearchResult->totalNumberOfFound = uVar1 + sVar3;
    }
    bVar2 = IsFindEnough(this,pSearchResult);
    if (!bVar2) {
      sVar3 = std::
              multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>
              ::size(pContainer);
      if (pSearchResult->startIdx < sVar3) {
        std::
        multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>
        ::begin((multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>
                 *)&local_20);
        local_1c._M_node = local_20;
        while( true ) {
          std::
          multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>
          ::end((multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>
                 *)&local_18);
          bVar2 = std::_Rb_tree_const_iterator<Search::AuctionId>::operator!=(&local_1c,&local_18);
          if (!bVar2) break;
          if (pSearchResult->startIdx == 0) {
            local_10 = pSearchResult->pOutAuctionItemInfoArray + pSearchResult->numberOfFound;
            pAVar4 = std::_Rb_tree_const_iterator<Search::AuctionId>::operator->(&local_1c);
            local_14 = (_Base_ptr)
                       GetAuctionItemInfo(this,pAVar4->auctionId,&pSearchResult->roi_search_category
                                          ,local_10);
            if (local_14 == (_Base_ptr)0x0) {
              pSearchResult->numberOfFound = pSearchResult->numberOfFound + 1;
            }
          }
          else {
            pSearchResult->startIdx = pSearchResult->startIdx - 1;
          }
          bVar2 = IsFindEnough(this,pSearchResult);
          if (bVar2) {
            return 0;
          }
          std::_Rb_tree_const_iterator<Search::AuctionId>::operator++(&local_1c);
        }
      }
      else {
        uVar1 = pSearchResult->startIdx;
        sVar3 = std::
                multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>
                ::size(pContainer);
        pSearchResult->startIdx = uVar1 - sVar3;
      }
    }
  }
  return 0;
}

// Address: 0x8081c44
// Name: Search::ROI_SetSearchResult
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1163
// Evidence: ev_f37172c302bd0731e900ba34fc339a47abce04fc296e492abee1a30731a20696
/* DWARF original prototype: DWORD ROI_SetSearchResult(Search * this, TSearchResult * pSearchResult,
   PAuctionIdContainer pContainer) */

DWORD __thiscall
Search::ROI_SetSearchResult
          (Search *this,TSearchResult *pSearchResult,PAuctionIdContainer pContainer)

{
  bool bVar1;
  AuctionId *pAVar2;
  _Const_Base_ptr local_b0 [2];
  AuctionItemInfo local_a5;
  _Rb_tree_const_iterator<Search::AuctionId> local_1c;
  _Rb_tree_const_iterator<Search::AuctionId> local_18;
  _Rb_tree_color local_14;
  AuctionItemInfo *local_10;
  
                    /* Unresolved local var: int result@[???]
                       Unresolved local var: _Rb_tree_const_iterator<Search::AuctionId> i@[???]
                       Unresolved local var: AuctionItemInfo * pAuctionItemInfo@[???]
                       Unresolved local var: AuctionItemInfo _tempSearchItemInfo@[???] */
  std::_Rb_tree_const_iterator<Search::AuctionId>::_Rb_tree_const_iterator(&local_1c);
  AuctionItemInfo::AuctionItemInfo(&local_a5);
  if (pContainer != (PAuctionIdContainer)0x0) {
    std::
    multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>::
    begin((multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>
           *)local_b0);
    local_1c._M_node = local_b0[0];
    while( true ) {
      std::
      multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>
      ::end((multiset<Search::AuctionId,_std::less<Search::AuctionId>,_std::allocator<Search::AuctionId>_>
             *)&local_18);
      bVar1 = std::_Rb_tree_const_iterator<Search::AuctionId>::operator!=(&local_1c,&local_18);
      if (!bVar1) break;
      local_10 = &local_a5;
      pAVar2 = std::_Rb_tree_const_iterator<Search::AuctionId>::operator->(&local_1c);
      local_14 = GetAuctionItemInfo(this,pAVar2->auctionId,&pSearchResult->roi_search_category,
                                    local_10);
      if (local_14 == _S_red) {
        if (pSearchResult->startIdx == 0) {
          if (pSearchResult->isFirstSearch != false) {
            pSearchResult->totalNumberOfFound = pSearchResult->totalNumberOfFound + 1;
          }
          bVar1 = IsFindEnough(this,pSearchResult);
          if (!bVar1) {
            memcpy(pSearchResult->pOutAuctionItemInfoArray + pSearchResult->numberOfFound,local_10,
                   0x89);
            pSearchResult->numberOfFound = pSearchResult->numberOfFound + 1;
          }
        }
        else {
          pSearchResult->startIdx = pSearchResult->startIdx - 1;
        }
      }
      std::_Rb_tree_const_iterator<Search::AuctionId>::operator++(&local_1c);
    }
  }
  return 0;
}

// Address: 0x8081db6
// Name: Search::SearchByRefineWrapper
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1224
// Evidence: ev_07f24391328b836dad7ad84ff1397302f0411d8ef3b43ee819333dec468a397b
/* DWARF original prototype: DWORD SearchByRefineWrapper(Search * this, BYTE refineFrom, BYTE
   refineTo, TSearchResult * pSearchResult, PRefineContainer pParent) */

DWORD __thiscall
Search::SearchByRefineWrapper
          (Search *this,BYTE refineFrom,BYTE refineTo,TSearchResult *pSearchResult,
          PRefineContainer pParent)

{
  bool bVar1;
  pair<const_unsigned_char,_Search::TAuctionIdContainer*> *ppVar2;
  _Base_ptr local_28;
  undefined1 local_24;
  BYTE local_20;
  _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_> local_14;
  _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_> local_10 [3];
  
  local_20 = refineFrom;
  local_24 = refineTo;
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>
                       pos@[???] */
  std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>::
  _Rb_tree_iterator(&local_14);
  std::
  map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
  ::lower_bound((map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
                 *)&local_28,(uchar *)pParent);
  local_14._M_node = local_28;
  while( true ) {
    std::
    map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
    ::upper_bound((map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
                   *)local_10,(uchar *)pParent);
    bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>::
            operator!=(&local_14,local_10);
    if (!bVar1) {
      return 0;
    }
    bVar1 = ROI_Category::isEmpty(&pSearchResult->roi_search_category);
    if (bVar1) {
      ppVar2 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>
               ::operator->(&local_14);
      SetSearchResult(this,pSearchResult,ppVar2->second);
    }
    else {
      ppVar2 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>
               ::operator->(&local_14);
      ROI_SetSearchResult(this,pSearchResult,ppVar2->second);
    }
    bVar1 = IsRequireStopSearch(this,pSearchResult);
    if (bVar1) break;
    std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>::
    operator++(&local_14);
  }
  return 0;
}

// Address: 0x8081eba
// Name: Search::SearchByUpgradeWrapper
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1246
// Evidence: ev_c247520856855a31f6ed0c53c8c0f0e396700cd91745aa2ef440d622647ad8ec
/* DWARF original prototype: DWORD SearchByUpgradeWrapper(Search * this, TItemIdParameter *
   pParameter, TSearchResult * pSearchResult, PUpgradeContainer pParent) */

DWORD __thiscall
Search::SearchByUpgradeWrapper
          (Search *this,TItemIdParameter *pParameter,TSearchResult *pSearchResult,
          PUpgradeContainer pParent)

{
  bool bVar1;
  pair<const_unsigned_char,_Search::TRefineContainer*> *ppVar2;
  _Base_ptr local_20 [3];
  _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_> local_14;
  _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_> local_10 [2];
  
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>
                       pos@[???] */
  std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>::
  _Rb_tree_iterator(&local_14);
  std::
  map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
  ::lower_bound((map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
                 *)local_20,(uchar *)pParent);
  local_14._M_node = local_20[0];
  while( true ) {
    std::
    map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
    ::upper_bound((map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
                   *)local_10,(uchar *)pParent);
    bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>::
            operator!=(&local_14,local_10);
    if (!bVar1) {
      return 0;
    }
    ppVar2 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>::
             operator->(&local_14);
    SearchByRefineWrapper
              (this,pParameter->refineStart,pParameter->refineEnd,&pParameter->searchResult,
               ppVar2->second);
    bVar1 = IsRequireStopSearch(this,pSearchResult);
    if (bVar1) break;
    std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>::operator++
              (&local_14);
  }
  return 0;
}

// Address: 0x8081f9e
// Name: Search::SearchByUpgradeWrapper
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1265
// Evidence: ev_c2a75eee1494c00e58578384a1d6b682307ed18cfe5d870ecd5ef45243c544da
/* DWARF original prototype: DWORD SearchByUpgradeWrapper(Search * this, TCategoryParameter *
   pParameter, TSearchResult * pSearchResult, PUpgradeContainer pParent) */

DWORD __thiscall
Search::SearchByUpgradeWrapper
          (Search *this,TCategoryParameter *pParameter,TSearchResult *pSearchResult,
          PUpgradeContainer pParent)

{
  bool bVar1;
  pair<const_unsigned_char,_Search::TRefineContainer*> *ppVar2;
  _Base_ptr local_20 [3];
  _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_> local_14;
  _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_> local_10 [2];
  
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>
                       pos@[???] */
  std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>::
  _Rb_tree_iterator(&local_14);
  std::
  map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
  ::lower_bound((map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
                 *)local_20,(uchar *)pParent);
  local_14._M_node = local_20[0];
  while( true ) {
    std::
    map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
    ::upper_bound((map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
                   *)local_10,(uchar *)pParent);
    bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>::
            operator!=(&local_14,local_10);
    if (!bVar1) {
      return 0;
    }
    ppVar2 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>::
             operator->(&local_14);
    SearchByRefineWrapper
              (this,pParameter->refineStart,pParameter->refineEnd,&pParameter->searchResult,
               ppVar2->second);
    bVar1 = IsRequireStopSearch(this,pSearchResult);
    if (bVar1) break;
    std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>::operator++
              (&local_14);
  }
  return 0;
}

// Address: 0x8082082
// Name: Search::SearchByUpgrade
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1285
// Evidence: ev_429f97db8e8f99acc2b75a32eb9c13f8bed39af583c346d50fa3db611640de7f
/* DWARF original prototype: DWORD SearchByUpgrade(Search * this, TItemIdParameter * pParameter,
   PUpgradeContainer pParent) */

DWORD __thiscall
Search::SearchByUpgrade(Search *this,TItemIdParameter *pParameter,PUpgradeContainer pParent)

{
  DWORD DVar1;
  
  DVar1 = SearchByUpgradeWrapper(this,pParameter,&pParameter->searchResult,pParent);
  return DVar1;
}

// Address: 0x80820ae
// Name: Search::SearchByUpgrade
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1294
// Evidence: ev_6235d3f4e9d205dd4df71c9ef6021fa4fe10a275360ac149ba02bff82e683718
/* DWARF original prototype: DWORD SearchByUpgrade(Search * this, TCategoryParameter * pParameter,
   PUpgradeContainer pParent) */

DWORD __thiscall
Search::SearchByUpgrade(Search *this,TCategoryParameter *pParameter,PUpgradeContainer pParent)

{
  DWORD DVar1;
  
  DVar1 = SearchByUpgradeWrapper(this,pParameter,&pParameter->searchResult,pParent);
  return DVar1;
}

// Address: 0x80820da
// Name: Search::SearchByItemIdUpgrade
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1356
// Evidence: ev_fb9edc6bb4c2ee06b9f6242da689ac36208fb3400282477d6c060550aa516c18
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: DWORD SearchByItemIdUpgrade(Search * this, TItemIdParameter *
   pParameter, PItemIdUpgradeContainer pParent) */

DWORD __thiscall
Search::SearchByItemIdUpgrade
          (Search *this,TItemIdParameter *pParameter,PItemIdUpgradeContainer pParent)

{
  bool bVar1;
  pair<const_long_unsigned_int,_Search::TUpgradeContainer*> *ppVar2;
  DWORD DVar3;
  _Base_ptr local_30 [3];
  _Base_ptr local_24;
  _Rb_tree_iterator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_> local_20;
  map<long_unsigned_int,_Search::TUpgradeContainer*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>_>
  local_1c;
  
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>
                       pos@[???]
                       Unresolved local var: ulong key@[???]
                       Unresolved local var: int i@[???]
                       Unresolved local var: STItemInfo * p_item_info@[???]
                       Unresolved local var: bool has_category_selected@[???]
                       Unresolved local var: BYTE upgrade_start_backup@[???]
                       Unresolved local var: BYTE upgrade_end_backup@[???] */
  std::_Rb_tree_iterator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>::
  _Rb_tree_iterator(&local_20);
  local_1c._M_t._M_impl._M_header._M_left._2_1_ = pParameter->upgradeStart;
  local_1c._M_t._M_impl._M_header._M_left._3_1_ = pParameter->upgradeEnd;
  local_1c._M_t._M_impl._M_header._M_left._1_1_ = pParameter->categoryStart < 0x9cb8;
  local_1c._M_t._M_impl._M_header._M_color = _S_red;
  do {
    if ((int)(uint)pParameter->itemIdNum <= (int)local_1c._M_t._M_impl._M_header._M_color) {
      return 0;
    }
    if ((local_1c._M_t._M_impl._M_header._M_left._1_1_ == '\0') ||
       (bVar1 = Auction::IsAvatarCategory(this->mpAuction,(uint)pParameter->categoryStart), !bVar1))
    {
      bVar1 = false;
    }
    else {
      bVar1 = true;
    }
    if (bVar1) {
      bVar1 = IsCategoryHasSocket(this,(uint)pParameter->categoryStart);
      if (bVar1) {
        pParameter->upgradeStart = '\x01';
        pParameter->upgradeEnd = '\x01';
      }
      else {
        pParameter->upgradeStart = '\0';
        pParameter->upgradeEnd = '\0';
      }
    }
    local_24 = (_Base_ptr)pParameter->pItemIdArray[local_1c._M_t._M_impl._M_header._M_color];
    std::
    map<long_unsigned_int,_Search::TUpgradeContainer*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>_>
    ::find((map<long_unsigned_int,_Search::TUpgradeContainer*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>_>
            *)local_30,(ulong *)pParent);
    local_20._M_node = local_30[0];
    std::
    map<long_unsigned_int,_Search::TUpgradeContainer*,_std::less<long_unsigned_int>,_std::allocator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>_>
    ::end(&local_1c);
    bVar1 = std::_Rb_tree_iterator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>
            ::operator!=(&local_20,
                         (_Rb_tree_iterator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>
                          *)&local_1c);
    if (bVar1) {
      local_1c._M_t._M_impl._M_header._M_parent =
           (_Base_ptr)Auction::GetItemInfo(this->mpAuction,(ulong)local_24);
      if ((STItemInfo *)local_1c._M_t._M_impl._M_header._M_parent == (STItemInfo *)0x0) {
        return 0x27;
      }
      SetIsAvatar(this,(uint)((STItemInfo *)local_1c._M_t._M_impl._M_header._M_parent)->category_);
      if ((local_1c._M_t._M_impl._M_header._M_left._1_1_ == '\x01') ||
         (bVar1 = IsAvatar(this), !bVar1)) {
        bVar1 = false;
      }
      else {
        bVar1 = true;
      }
      if (bVar1) {
        pParameter->upgradeStart = '\0';
        pParameter->upgradeEnd = '\x01';
      }
      ppVar2 = std::
               _Rb_tree_iterator<std::pair<const_long_unsigned_int,_Search::TUpgradeContainer*>_>::
               operator->(&local_20);
      DVar3 = SearchByUpgrade(this,pParameter,ppVar2->second);
      if (DVar3 != 0) {
        return 0x14;
      }
      bVar1 = IsRequireStopSearch(this,&pParameter->searchResult);
      if (bVar1) {
        return 0;
      }
    }
    pParameter->upgradeStart = local_1c._M_t._M_impl._M_header._M_left._2_1_;
    pParameter->upgradeEnd = local_1c._M_t._M_impl._M_header._M_left._3_1_;
    local_1c._M_t._M_impl._M_header._M_color = local_1c._M_t._M_impl._M_header._M_color + _S_black;
  } while( true );
}

// Address: 0x80822ee
// Name: Search::IsValidCategory
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1422
// Evidence: ev_10794cf1be2681da9190e645fb6fd36f15b9d822b131968475c1874e5547b855
/* DWARF original prototype: bool IsValidCategory(Search * this, WORD category,
   STATE_SEARCH_MODULE_OPERATION operation) */

bool __thiscall
Search::IsValidCategory(Search *this,WORD category,STATE_SEARCH_MODULE_OPERATION operation)

{
  bool local_5;
  
                    /* Unresolved local var: bool is_valid_category@[???] */
  if (((((((category < 0x277b) || ((0x27d8 < category && (category < 0x27df)))) ||
         ((0x283c < category && (category < 0x2843)))) ||
        ((((0x28a0 < category && (category < 0x28a7)) ||
          ((0x2904 < category && (category < 0x290b)))) ||
         ((0x2968 < category && (category < 0x296d)))))) ||
       (((0x29cc < category && (category < 0x29d3)) ||
        (((((10999 < category && (category < 0x2aff)) ||
           ((0x2b5b < category && (category < 0x2b62)))) ||
          (((0x2bbf < category && (category < 0x2bc6)) ||
           ((0x2c23 < category && (category < 0x2c2a)))))) ||
         ((((0x2c87 < category && (category < 0x2c8e)) ||
           ((11999 < category && (category < 0x2ee5)))) ||
          (((12999 < category && (category < 0x32cf)) || ((13999 < category && (category < 0x36b5)))
           ))))))))) ||
      (((((((14999 < category && (category < 0x3dc4)) || ((16999 < category && (category < 0x4594)))
           ) || ((18999 < category && (category < 0x4d64)))) ||
         ((20999 < category && (category < 0x5534)))) ||
        ((((22999 < category && (category < 0x5d04)) || ((24999 < category && (category < 0x64d4))))
         || ((29999 < category && (category < 0x7599)))))) ||
       ((30999 < category && (category < 0x7a4a)))))) ||
     ((((31999 < category && (category < 0x7d71)) || ((32999 < category && (category < 0x80ed)))) ||
      ((33999 < category && (category < 0x84d1)))))) {
    local_5 = true;
  }
  else {
    local_5 = false;
  }
  if ((operation != STATE_SEARCH) && (local_5 != false)) {
    if (((((category == 10000) ||
          (((category == 0x2775 || (category == 0x27d9)) || (category == 0x283d)))) ||
         (((category == 0x28a1 || (category == 0x2905)) || (category == 11000)))) ||
        ((((category == 0x2af9 || (category == 0x2b5c)) ||
          ((category == 0x2bc0 ||
           ((((category == 0x2c24 || (category == 0x2c88)) || (category == 12000)) ||
            ((category == 13000 || (category == 14000)))))))) ||
         ((category == 15000 || ((category == 0x3a99 || (category == 0x3afd)))))))) ||
       (((((((category == 0x3b61 ||
             (((category == 0x3bc5 || (category == 0x3c29)) || (category == 0x3cf1)))) ||
            (((category == 0x3d55 || (category == 0x3db9)) || (category == 17000)))) ||
           ((category == 0x4269 || (category == 0x42cd)))) ||
          (((category == 0x4331 ||
            (((category == 0x4395 || (category == 0x43f9)) || (category == 0x44c1)))) ||
           (((category == 0x4525 || (category == 0x4589)) ||
            ((category == 19000 ||
             ((((((category == 0x4a39 || (category == 0x4a9d)) ||
                 ((category == 0x4b01 ||
                  ((((category == 0x4b65 || (category == 0x4bc9)) || (category == 0x4c91)) ||
                   ((category == 0x4cf5 || (category == 0x4d59)))))))) || (category == 21000)) ||
               ((category == 0x5209 || (category == 0x526d)))) ||
              ((((category == 0x52d1 ||
                 (((category == 0x5335 || (category == 0x5399)) || (category == 0x5461)))) ||
                (((category == 0x54c5 || (category == 0x5529)) || (category == 23000)))) ||
               (((category == 0x59d9 || (category == 0x5a3d)) ||
                ((category == 0x5aa1 ||
                 (((category == 0x5b05 || (category == 0x5b69)) || (category == 0x5c31))))))))))))))
           )))) || ((category == 0x5c95 || (category == 0x5cf9)))) ||
        ((category == 25000 ||
         (((category == 0x61a9 || (category == 0x620d)) ||
          ((category == 0x6271 ||
           ((((category == 0x62d5 || (category == 0x6339)) || (category == 0x6401)) ||
            ((category == 0x6465 || (category == 0x64c9)))))))))))))) {
      local_5 = false;
    }
    else {
      local_5 = true;
    }
  }
  return local_5;
}

// Address: 0x8082810
// Name: Search::IsValidRefine
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1581
// Evidence: ev_70cbe5981e92292a7b1af870227b5c6205e8259c7ea85afb823a73997655c919
/* DWARF original prototype: bool IsValidRefine(Search * this, BYTE refine) */

bool __thiscall Search::IsValidRefine(Search *this,BYTE refine)

{
  return refine < 8;
}

// Address: 0x8082826
// Name: Search::IsValidRefineRange
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1587
// Evidence: ev_ce4fe2f2e6ad9d165f1e34eec2d1248cea692ea4c85c37b6285aefbe86a0a1ff
/* DWARF original prototype: bool IsValidRefineRange(Search * this, BYTE refineStart, BYTE
   refineEnd) */

bool __thiscall Search::IsValidRefineRange(Search *this,BYTE refineStart,BYTE refineEnd)

{
  bool bVar1;
  
  bVar1 = IsValidRefine(this,refineStart);
  if (((bVar1) && (bVar1 = IsValidRefine(this,refineEnd), bVar1)) && (refineStart <= refineEnd)) {
    return true;
  }
  return false;
}

// Address: 0x808287e
// Name: Search::IsValidUpgrade
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1605
// Evidence: ev_93dbb67c2e4fe96374911cb8bf3cd44833630f2af6d4430337a546bf4e2e989f
/* DWARF original prototype: bool IsValidUpgrade(Search * this, BYTE upgrade) */

bool __thiscall Search::IsValidUpgrade(Search *this,BYTE upgrade)

{
  return upgrade < 0x20;
}

// Address: 0x8082894
// Name: Search::IsValidUpgradeRange
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1613
// Evidence: ev_416de14c35f94981698952af1865f41b8fa814748bb42057d5a50b84c80906fe
/* DWARF original prototype: bool IsValidUpgradeRange(Search * this, BYTE upgradeStart, BYTE
   upgradeEnd) */

bool __thiscall Search::IsValidUpgradeRange(Search *this,BYTE upgradeStart,BYTE upgradeEnd)

{
  bool bVar1;
  
  bVar1 = IsValidUpgrade(this,upgradeStart);
  if (((bVar1) && (bVar1 = IsValidUpgrade(this,upgradeEnd), bVar1)) && (upgradeStart <= upgradeEnd))
  {
    return true;
  }
  return false;
}

// Address: 0x80828ec
// Name: Search::IsValidRarity
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1625
// Evidence: ev_d20c892c774ff7b11ba370b204fb9901521ae1cf0cd9d63a3a01b999e221f373
/* DWARF original prototype: bool IsValidRarity(Search * this, BYTE rarity) */

bool __thiscall Search::IsValidRarity(Search *this,BYTE rarity)

{
  return rarity < 7;
}

// Address: 0x8082902
// Name: Search::IsSpecificRarity
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1634
// Evidence: ev_8b10d30f9d173c66e4035031e772b885a0ce53617c5b33bac10ee3403c5ab762
/* DWARF original prototype: bool IsSpecificRarity(Search * this, BYTE rarity) */

bool __thiscall Search::IsSpecificRarity(Search *this,BYTE rarity)

{
  return rarity < 6;
}

// Address: 0x8082918
// Name: Search::IsSpecificLv
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1647
// Evidence: ev_2c3827666394148bb6f8c7bbee8553e375dc29745ceb60cb726c245a68c586d6
/* DWARF original prototype: bool IsSpecificLv(Search * this, TCategoryParameter * pParameter) */

bool __thiscall Search::IsSpecificLv(Search *this,TCategoryParameter *pParameter)

{
  bool bVar1;
  
  if ((pParameter->lvStart < 1) || (0x46 < pParameter->lvStart)) {
    bVar1 = false;
  }
  else {
    bVar1 = true;
  }
  return bVar1;
}

// Address: 0x808293e
// Name: Search::SearchByRefineLv
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1662
// Evidence: ev_fe350cb2186b6a42424175cee6014b6a29250549c3c94fce9add7eb954881e3f
/* DWARF original prototype: DWORD SearchByRefineLv(Search * this, TCategoryParameter * pParameter,
   PRefineLvContainer pParent) */

DWORD __thiscall
Search::SearchByRefineLv(Search *this,TCategoryParameter *pParameter,PRefineLvContainer pParent)

{
  bool bVar1;
  pair<const_unsigned_char,_Search::TRefineContainer*> *ppVar2;
  DWORD DVar3;
  _Base_ptr local_20 [3];
  _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_> local_14;
  _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_> local_10 [3];
  
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>
                       pos@[???] */
  std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>::
  _Rb_tree_iterator(&local_14);
  std::
  map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
  ::lower_bound((map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
                 *)local_20,(uchar *)pParent);
  local_14._M_node = local_20[0];
  while( true ) {
    std::
    map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
    ::upper_bound((map<unsigned_char,_Search::TRefineContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>_>
                   *)local_10,(uchar *)pParent);
    bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>::
            operator!=(&local_14,local_10);
    if (!bVar1) {
      return 0;
    }
    ppVar2 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>::
             operator->(&local_14);
    DVar3 = SearchByLv(this,pParameter,ppVar2->second);
    if (DVar3 != 0) break;
    bVar1 = IsRequireStopSearch(this,&pParameter->searchResult);
    if (bVar1) {
      return 0;
    }
    std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineContainer*>_>::operator++
              (&local_14);
  }
  return 0x34;
}

// Address: 0x8082a12
// Name: Search::SearchByLv
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1681
// Evidence: ev_181e22f7e5baaa18b88dbcac12ff5dc8d953d58df2249a7fd640a4d5c627b801
/* DWARF original prototype: DWORD SearchByLv(Search * this, TCategoryParameter * pParameter,
   PLvContainer pParent) */

DWORD __thiscall
Search::SearchByLv(Search *this,TCategoryParameter *pParameter,PLvContainer pParent)

{
  bool bVar1;
  pair<const_unsigned_char,_Search::TAuctionIdContainer*> *ppVar2;
  _Base_ptr local_30 [3];
  _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_> local_24;
  undefined1 local_1d;
  map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
  local_1c;
  
                    /* Unresolved local var: int result@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>
                       pos@[???]
                       Unresolved local var: TSearchResult * pSearchResult@[???] */
  std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>::
  _Rb_tree_iterator(&local_24);
  local_1c._M_t._M_impl._M_header._M_left = (_Base_ptr)&pParameter->searchResult;
  (pParameter->searchResult).category = -1;
  local_1d = (undefined1)pParameter->lvStart;
  std::
  map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
  ::lower_bound((map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
                 *)local_30,(uchar *)pParent);
  local_24._M_node = local_30[0];
  while( true ) {
    local_1c._M_t._M_impl._M_header._M_color._3_1_ = (undefined1)pParameter->lvEnd;
    std::
    map<unsigned_char,_Search::TAuctionIdContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>_>
    ::upper_bound(&local_1c,(uchar *)pParent);
    bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>::
            operator!=(&local_24,
                       (_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>
                        *)&local_1c);
    if (!bVar1) {
      return 0;
    }
    bVar1 = ROI_Category::isEmpty
                      ((ROI_Category *)((int)local_1c._M_t._M_impl._M_header._M_left + 0x18));
    if (bVar1) {
      ppVar2 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>
               ::operator->(&local_24);
      SetSearchResult(this,(TSearchResult *)local_1c._M_t._M_impl._M_header._M_left,ppVar2->second);
    }
    else {
      ppVar2 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>
               ::operator->(&local_24);
      ROI_SetSearchResult(this,(TSearchResult *)local_1c._M_t._M_impl._M_header._M_left,
                          ppVar2->second);
    }
    bVar1 = IsRequireStopSearch(this,(TSearchResult *)local_1c._M_t._M_impl._M_header._M_left);
    if (bVar1) break;
    std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TAuctionIdContainer*>_>::
    operator++(&local_24);
  }
  return 0;
}

// Address: 0x8082b30
// Name: Search::SearchByUpgradeLv
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1713
// Evidence: ev_15637030f6c949384ff36d4bc9934a4b3d96e99002b96a300e7f89f362ceb504
/* DWARF original prototype: DWORD SearchByUpgradeLv(Search * this, TCategoryParameter * pParameter,
   PUpgradeLvContainer pParent) */

DWORD __thiscall
Search::SearchByUpgradeLv(Search *this,TCategoryParameter *pParameter,PUpgradeLvContainer pParent)

{
  bool bVar1;
  pair<const_unsigned_char,_Search::TRefineLvContainer*> *ppVar2;
  DWORD DVar3;
  _Base_ptr local_20 [3];
  _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_> local_14;
  _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_> local_10 [3];
  
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>
                       pos@[???] */
  std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>::
  _Rb_tree_iterator(&local_14);
  std::
  map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
  ::lower_bound((map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
                 *)local_20,(uchar *)pParent);
  local_14._M_node = local_20[0];
  while( true ) {
    std::
    map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
    ::upper_bound((map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
                   *)local_10,(uchar *)pParent);
    bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>::
            operator!=(&local_14,local_10);
    if (!bVar1) {
      return 0;
    }
    ppVar2 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>::
             operator->(&local_14);
    DVar3 = SearchByRefineLv(this,pParameter,ppVar2->second);
    if (DVar3 != 0) break;
    bVar1 = IsRequireStopSearch(this,&pParameter->searchResult);
    if (bVar1) {
      return 0;
    }
    std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>::operator++
              (&local_14);
  }
  return 0x18;
}

// Address: 0x8082c04
// Name: Search::SearchByRarityUpgrade
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1739
// Evidence: ev_e43a77a5b4181f988bfb9046bbd8d2607c6d36ce39949e4f9ec0a5cfee071973
/* DWARF original prototype: DWORD SearchByRarityUpgrade(Search * this, TCategoryParameter *
   pParameter, PRarityUpgradeContainer pParent) */

DWORD __thiscall
Search::SearchByRarityUpgrade
          (Search *this,TCategoryParameter *pParameter,PRarityUpgradeContainer pParent)

{
  bool bVar1;
  pair<const_unsigned_char,_Search::TRefineLvContainer*> *ppVar2;
  DWORD DVar3;
  _Base_ptr local_20 [2];
  _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_> local_18;
  BYTE local_11;
  _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_> local_10 [3];
  
                    /* Unresolved local var: BYTE key@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>
                       pos@[???] */
  local_11 = pParameter->rarity;
  std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>::
  _Rb_tree_iterator(&local_18);
  std::
  map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
  ::find((map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
          *)local_20,(uchar *)pParent);
  local_18._M_node = local_20[0];
  std::
  map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
  ::end((map<unsigned_char,_Search::TRefineLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>_>
         *)local_10);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>::
          operator!=(local_10,&local_18);
  if (bVar1) {
    ppVar2 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TRefineLvContainer*>_>::
             operator->(&local_18);
    DVar3 = SearchByUpgrade(this,pParameter,ppVar2->second);
    if (DVar3 != 0) {
      return 0x16;
    }
  }
  return 0;
}

// Address: 0x8082ca8
// Name: Search::SearchByRarityUpgradeLv
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1759
// Evidence: ev_beb486608ca2881741fdcad6e1b815972d1c5b3cc026be43e81732a56ced7a7d
/* DWARF original prototype: DWORD SearchByRarityUpgradeLv(Search * this, TCategoryParameter *
   pParameter, PRarityUpgradeLvContainer pParent) */

DWORD __thiscall
Search::SearchByRarityUpgradeLv
          (Search *this,TCategoryParameter *pParameter,PRarityUpgradeLvContainer pParent)

{
  bool bVar1;
  pair<const_unsigned_char,_Search::TUpgradeLvContainer*> *ppVar2;
  DWORD DVar3;
  _Base_ptr local_20 [2];
  _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_> local_18;
  BYTE local_11;
  _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_> local_10 [3];
  
                    /* Unresolved local var: BYTE key@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>
                       pos@[???] */
  local_11 = pParameter->rarity;
  std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>::
  _Rb_tree_iterator(&local_18);
  std::
  map<unsigned_char,_Search::TUpgradeLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>_>
  ::find((map<unsigned_char,_Search::TUpgradeLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>_>
          *)local_20,(uchar *)pParent);
  local_18._M_node = local_20[0];
  std::
  map<unsigned_char,_Search::TUpgradeLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>_>
  ::end((map<unsigned_char,_Search::TUpgradeLvContainer*,_std::less<unsigned_char>,_std::allocator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>_>
         *)local_10);
  bVar1 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>::
          operator!=(local_10,&local_18);
  if (bVar1) {
    ppVar2 = std::_Rb_tree_iterator<std::pair<const_unsigned_char,_Search::TUpgradeLvContainer*>_>::
             operator->(&local_18);
    DVar3 = SearchByUpgradeLv(this,pParameter,ppVar2->second);
    if (DVar3 != 0) {
      return 0x15;
    }
  }
  return 0;
}

// Address: 0x8082d4c
// Name: Search::SearchByCategoryUpgrade
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1779
// Evidence: ev_820ca72ce9c0857704e4d1495faa1ad322ef985d3de29e5b2ba63d203ffaf7df
/* DWARF original prototype: DWORD SearchByCategoryUpgrade(Search * this, TCategoryParameter *
   pParameter, PCategoryUpgradeContainer pParent) */

DWORD __thiscall
Search::SearchByCategoryUpgrade
          (Search *this,TCategoryParameter *pParameter,PCategoryUpgradeContainer pParent)

{
  bool bVar1;
  pair<const_short_unsigned_int,_Search::TUpgradeContainer*> *ppVar2;
  DWORD DVar3;
  _Base_ptr local_20 [3];
  _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_> local_14;
  _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_> local_10 [3];
  
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>
                       pos@[???] */
  std::_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>::
  _Rb_tree_iterator(&local_14);
  std::
  map<short_unsigned_int,_Search::TUpgradeContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>_>
  ::lower_bound((map<short_unsigned_int,_Search::TUpgradeContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>_>
                 *)local_20,(ushort *)pParent);
  local_14._M_node = local_20[0];
  while( true ) {
    std::
    map<short_unsigned_int,_Search::TUpgradeContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>_>
    ::upper_bound((map<short_unsigned_int,_Search::TUpgradeContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>_>
                   *)local_10,(ushort *)pParent);
    bVar1 = std::_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>
            ::operator!=(&local_14,local_10);
    if (!bVar1) {
      return 0;
    }
    ppVar2 = std::
             _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>::
             operator->(&local_14);
    SetIsAvatar(this,(uint)ppVar2->first);
    ppVar2 = std::
             _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>::
             operator->(&local_14);
    DVar3 = SearchByUpgrade(this,pParameter,ppVar2->second);
    if (DVar3 != 0) break;
    bVar1 = IsRequireStopSearch(this,&pParameter->searchResult);
    if (bVar1) {
      return 0;
    }
    std::_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeContainer*>_>::
    operator++(&local_14);
  }
  return 0x18;
}

// Address: 0x8082e3c
// Name: Search::SearchByCategoryUpgradeLv
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1802
// Evidence: ev_a5909b3f810cf19bccaa8ef9917cd6ea4fe257e97a16c85603732255d2456a94
/* DWARF original prototype: DWORD SearchByCategoryUpgradeLv(Search * this, TCategoryParameter *
   pParameter, PCategoryUpgradeLvContainer pParent) */

DWORD __thiscall
Search::SearchByCategoryUpgradeLv
          (Search *this,TCategoryParameter *pParameter,PCategoryUpgradeLvContainer pParent)

{
  bool bVar1;
  pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*> *ppVar2;
  DWORD DVar3;
  _Base_ptr local_20 [3];
  _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_> local_14;
  _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_> local_10 [3]
  ;
  
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>
                       pos@[???] */
  std::_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>::
  _Rb_tree_iterator(&local_14);
  std::
  map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
  ::lower_bound((map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
                 *)local_20,(ushort *)pParent);
  local_14._M_node = local_20[0];
  while( true ) {
    std::
    map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
    ::upper_bound((map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
                   *)local_10,(ushort *)pParent);
    bVar1 = std::
            _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>::
            operator!=(&local_14,local_10);
    if (!bVar1) {
      return 0;
    }
    ppVar2 = std::
             _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>::
             operator->(&local_14);
    SetIsAvatar(this,(uint)ppVar2->first);
    ppVar2 = std::
             _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>::
             operator->(&local_14);
    DVar3 = SearchByUpgradeLv(this,pParameter,ppVar2->second);
    if (DVar3 != 0) break;
    bVar1 = IsRequireStopSearch(this,&pParameter->searchResult);
    if (bVar1) {
      return 0;
    }
    std::_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>::
    operator++(&local_14);
  }
  return 0x17;
}

// Address: 0x8082f2c
// Name: Search::SearchByCategoryRarityUpgrade
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1825
// Evidence: ev_08e1f02ab66daf84b242ba4b3981590bab7be8e8ea692355dbc2118f1da65386
/* DWARF original prototype: DWORD SearchByCategoryRarityUpgrade(Search * this, TCategoryParameter *
   pParameter, PCategoryRarityUpgradeContainer pParent) */

DWORD __thiscall
Search::SearchByCategoryRarityUpgrade
          (Search *this,TCategoryParameter *pParameter,PCategoryRarityUpgradeContainer pParent)

{
  bool bVar1;
  pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*> *ppVar2;
  DWORD DVar3;
  _Base_ptr local_20 [3];
  _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_> local_14;
  _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_> local_10 [3]
  ;
  
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>
                       pos@[???] */
  std::_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>::
  _Rb_tree_iterator(&local_14);
  std::
  map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
  ::lower_bound((map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
                 *)local_20,(ushort *)pParent);
  local_14._M_node = local_20[0];
  while( true ) {
    std::
    map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
    ::upper_bound((map<short_unsigned_int,_Search::TUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>_>
                   *)local_10,(ushort *)pParent);
    bVar1 = std::
            _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>::
            operator!=(&local_14,local_10);
    if (!bVar1) {
      return 0;
    }
    ppVar2 = std::
             _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>::
             operator->(&local_14);
    SetIsAvatar(this,(uint)ppVar2->first);
    ppVar2 = std::
             _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>::
             operator->(&local_14);
    DVar3 = SearchByRarityUpgrade(this,pParameter,ppVar2->second);
    if (DVar3 != 0) break;
    bVar1 = IsRequireStopSearch(this,&pParameter->searchResult);
    if (bVar1) {
      return 0;
    }
    std::_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TUpgradeLvContainer*>_>::
    operator++(&local_14);
  }
  return 0x16;
}

// Address: 0x808301c
// Name: Search::SetIsAvatar
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1845
// Evidence: ev_9ae724301a9590f54ad02152d486d4cd10ae7c3fb8305d9da4bb065355b393e6
/* DWARF original prototype: void SetIsAvatar(Search * this, int category) */

void __thiscall Search::SetIsAvatar(Search *this,int category)

{
  bool bVar1;
  
  bVar1 = Auction::IsAvatarCategory(this->mpAuction,category);
  this->mIsAvatar = bVar1;
  return;
}

// Address: 0x8083042
// Name: Search::IsAvatar
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1851
// Evidence: ev_60038c0691f7c29141d8ef8799ed130c2e7b04378935b4c79417f76b01886bf7
/* DWARF original prototype: bool IsAvatar(Search * this) */

bool __thiscall Search::IsAvatar(Search *this)

{
  return this->mIsAvatar;
}

// Address: 0x8083052
// Name: Search::SearchByCategoryRarityUpgradeLv
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1860
// Evidence: ev_8281fdc48ba904d972ee9531306406da20dcc8adbe242657cede51b134edb871
/* DWARF original prototype: DWORD SearchByCategoryRarityUpgradeLv(Search * this, TCategoryParameter
   * pParameter, PCategoryRarityUpgradeLvContainer pParent) */

DWORD __thiscall
Search::SearchByCategoryRarityUpgradeLv
          (Search *this,TCategoryParameter *pParameter,PCategoryRarityUpgradeLvContainer pParent)

{
  bool bVar1;
  pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*> *ppVar2;
  DWORD DVar3;
  _Base_ptr local_20 [3];
  _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>
  local_14;
  _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>
  local_10 [3];
  
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>
                       pos@[???] */
  std::_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>::
  _Rb_tree_iterator(&local_14);
  std::
  map<short_unsigned_int,_Search::TRarityUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>_>
  ::lower_bound((map<short_unsigned_int,_Search::TRarityUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>_>
                 *)local_20,(ushort *)pParent);
  local_14._M_node = local_20[0];
  while( true ) {
    std::
    map<short_unsigned_int,_Search::TRarityUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>_>
    ::upper_bound((map<short_unsigned_int,_Search::TRarityUpgradeLvContainer*,_std::less<short_unsigned_int>,_std::allocator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>_>
                   *)local_10,(ushort *)pParent);
    bVar1 = std::
            _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>
            ::operator!=(&local_14,local_10);
    if (!bVar1) {
      return 0;
    }
    ppVar2 = std::
             _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>
             ::operator->(&local_14);
    SetIsAvatar(this,(uint)ppVar2->first);
    ppVar2 = std::
             _Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>
             ::operator->(&local_14);
    DVar3 = SearchByRarityUpgradeLv(this,pParameter,ppVar2->second);
    if (DVar3 != 0) break;
    bVar1 = IsRequireStopSearch(this,&pParameter->searchResult);
    if (bVar1) {
      return 0;
    }
    std::_Rb_tree_iterator<std::pair<const_short_unsigned_int,_Search::TRarityUpgradeLvContainer*>_>
    ::operator++(&local_14);
  }
  return 0x15;
}

// Address: 0x8083142
// Name: Search::FindByItem
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1885
// Evidence: ev_49daea01dbb2f95cf42fac2d66492a6cc06d6f9373b6977c82d70cf99e8a88f5
/* DWARF original prototype: DWORD FindByItem(Search * this, PSearchByItemId pSearchByItemId, ulong
   * pItemIdArray, uint * pTotalNumberOfFound, ushort * pNumberOfFound, AuctionItemInfo *
   pOutAuctionItemInfoArray) */

DWORD __thiscall
Search::FindByItem(Search *this,PSearchByItemId pSearchByItemId,ulong *pItemIdArray,
                  uint *pTotalNumberOfFound,ushort *pNumberOfFound,
                  AuctionItemInfo *pOutAuctionItemInfoArray)

{
  TItemIdParameter *pTVar1;
  bool bVar2;
  int iVar3;
  DWORD DVar4;
  
                    /* Unresolved local var: int result@[???] */
  if ((FindByItem(TSearchByItemId_*,unsigned_long*,unsigned_int*,unsigned_short*,AuctionItemInfo*)::
       search_by_item_id_parameter == '\0') &&
     (iVar3 = __cxa_guard_acquire(&FindByItem(TSearchByItemId_*,unsigned_long*,unsigned_int*,unsigned_short*,AuctionItemInfo*)
                                   ::search_by_item_id_parameter), iVar3 != 0)) {
    TItemIdParameter::TItemIdParameter(&FindByItem::lexical_block_0::search_by_item_id_parameter);
    __cxa_guard_release(&FindByItem(TSearchByItemId_*,unsigned_long*,unsigned_int*,unsigned_short*,AuctionItemInfo*)
                         ::search_by_item_id_parameter);
  }
  if (pSearchByItemId->itemIdNum < 0x15) {
    bVar2 = IsValidUpgradeRange(this,pSearchByItemId->upgradeStart,pSearchByItemId->upgradeEnd);
    if (bVar2) {
      bVar2 = IsValidRefineRange(this,pSearchByItemId->refineStart,pSearchByItemId->refineEnd);
      if (bVar2) {
        bVar2 = Auction::IsAvatarCategory(this->mpAuction,(uint)pSearchByItemId->category);
        if (bVar2) {
          FindByItem::lexical_block_0::p_parameter->categoryStart = pSearchByItemId->category;
        }
        else {
          FindByItem::lexical_block_0::p_parameter->categoryStart = 0;
        }
        FindByItem::lexical_block_0::p_parameter->itemIdNum = pSearchByItemId->itemIdNum;
        FindByItem::lexical_block_0::p_parameter->pItemIdArray = pItemIdArray;
        FindByItem::lexical_block_0::p_parameter->upgradeStart = pSearchByItemId->upgradeStart;
        FindByItem::lexical_block_0::p_parameter->upgradeEnd = pSearchByItemId->upgradeEnd;
        (FindByItem::lexical_block_0::p_parameter->searchResult).startIdx =
             pSearchByItemId->startIndex;
        (FindByItem::lexical_block_0::p_parameter->searchResult).isFirstSearch =
             pSearchByItemId->startIndex == 0;
        (FindByItem::lexical_block_0::p_parameter->searchResult).pOutAuctionItemInfoArray =
             pOutAuctionItemInfoArray;
        (FindByItem::lexical_block_0::p_parameter->searchResult).numberOfFound = 0;
        (FindByItem::lexical_block_0::p_parameter->searchResult).totalNumberOfFound = 0;
        pTVar1 = FindByItem::lexical_block_0::p_parameter;
        *(undefined4 *)
         &(FindByItem::lexical_block_0::p_parameter->searchResult).roi_search_category.field_0 =
             *(undefined4 *)&(pSearchByItemId->ROI_Search_category_key).field_0;
        *(undefined4 *)((int)&(pTVar1->searchResult).roi_search_category.field_0 + 4) =
             *(undefined4 *)((int)&(pSearchByItemId->ROI_Search_category_key).field_0 + 4);
        (pTVar1->searchResult).roi_search_category.field_1 =
             (pSearchByItemId->ROI_Search_category_key).field_1;
        FindByItem::lexical_block_0::p_parameter->refineStart = pSearchByItemId->refineStart;
        FindByItem::lexical_block_0::p_parameter->refineEnd = pSearchByItemId->refineEnd;
        DVar4 = SearchByItemIdUpgrade
                          (this,FindByItem::lexical_block_0::p_parameter,
                           &this->mItemIdUpgradeContainer);
        if (DVar4 == 0) {
          *pNumberOfFound = (FindByItem::lexical_block_0::p_parameter->searchResult).numberOfFound;
          *pTotalNumberOfFound =
               (FindByItem::lexical_block_0::p_parameter->searchResult).totalNumberOfFound;
          DVar4 = 0;
        }
      }
      else {
        DVar4 = 0x33;
      }
    }
    else {
      DVar4 = 0x1c;
    }
  }
  else {
    DVar4 = 0x1d;
  }
  return DVar4;
}

// Address: 0x8083342
// Name: Search::FindByCategory
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:1947
// Evidence: ev_990c564391f73f2741484dccfc6f9ab1142e217dc014576305b400c98b00b82f
/* DWARF original prototype: DWORD FindByCategory(Search * this, PSearchByCategory
   pSearchByCategory, uint * pTotalNumberOfFound, ushort * pNumberOfFound, AuctionItemInfo *
   pOutAuctionItemInfoArray) */

DWORD __thiscall
Search::FindByCategory
          (Search *this,PSearchByCategory pSearchByCategory,uint *pTotalNumberOfFound,
          ushort *pNumberOfFound,AuctionItemInfo *pOutAuctionItemInfoArray)

{
  TCategoryParameter *pTVar1;
  bool bVar2;
  WORD WVar3;
  int iVar4;
  DWORD local_10;
  
                    /* Unresolved local var: int result@[???] */
  if ((FindByCategory(TSearchByCategory_*,unsigned_int*,unsigned_short*,AuctionItemInfo*)::
       search_by_category_parameter == '\0') &&
     (iVar4 = __cxa_guard_acquire(&FindByCategory(TSearchByCategory_*,unsigned_int*,unsigned_short*,AuctionItemInfo*)
                                   ::search_by_category_parameter), iVar4 != 0)) {
    TCategoryParameter::TCategoryParameter
              (&FindByCategory::lexical_block_0::search_by_category_parameter);
    __cxa_guard_release(&FindByCategory(TSearchByCategory_*,unsigned_int*,unsigned_short*,AuctionItemInfo*)
                         ::search_by_category_parameter);
  }
  bVar2 = IsValidCategory(this,pSearchByCategory->category,STATE_SEARCH);
  if (bVar2) {
    bVar2 = IsValidRarity(this,pSearchByCategory->rarity);
    if (bVar2) {
      bVar2 = IsValidUpgradeRange(this,pSearchByCategory->upgradeStart,pSearchByCategory->upgradeEnd
                                 );
      if (bVar2) {
        bVar2 = IsValidRefineRange(this,pSearchByCategory->refineStart,pSearchByCategory->refineEnd)
        ;
        pTVar1 = FindByCategory::lexical_block_0::p_parameter;
        if (bVar2) {
          if (pSearchByCategory->lvEnd < pSearchByCategory->lvStart) {
            local_10 = 0x1b;
          }
          else if ((pSearchByCategory->lvStart < 0x47) && (pSearchByCategory->lvEnd < 0x47)) {
            WVar3 = FindNextSameLevelCategory(this,pSearchByCategory->category);
            pTVar1->categoryEnd = WVar3;
            FindByCategory::lexical_block_0::p_parameter->categoryStart =
                 pSearchByCategory->category;
            FindByCategory::lexical_block_0::p_parameter->rarity = pSearchByCategory->rarity;
            FindByCategory::lexical_block_0::p_parameter->upgradeStart =
                 pSearchByCategory->upgradeStart;
            FindByCategory::lexical_block_0::p_parameter->upgradeEnd = pSearchByCategory->upgradeEnd
            ;
            FindByCategory::lexical_block_0::p_parameter->lvStart = (uint)pSearchByCategory->lvStart
            ;
            FindByCategory::lexical_block_0::p_parameter->lvEnd = (uint)pSearchByCategory->lvEnd;
            FindByCategory::lexical_block_0::p_parameter->refineStart =
                 pSearchByCategory->refineStart;
            FindByCategory::lexical_block_0::p_parameter->refineEnd = pSearchByCategory->refineEnd;
            (FindByCategory::lexical_block_0::p_parameter->searchResult).startIdx =
                 pSearchByCategory->startIndex;
            (FindByCategory::lexical_block_0::p_parameter->searchResult).isFirstSearch =
                 pSearchByCategory->startIndex == 0;
            (FindByCategory::lexical_block_0::p_parameter->searchResult).pOutAuctionItemInfoArray =
                 pOutAuctionItemInfoArray;
            (FindByCategory::lexical_block_0::p_parameter->searchResult).numberOfFound = 0;
            (FindByCategory::lexical_block_0::p_parameter->searchResult).totalNumberOfFound = 0;
            pTVar1 = FindByCategory::lexical_block_0::p_parameter;
            *(undefined4 *)
             &(FindByCategory::lexical_block_0::p_parameter->searchResult).roi_search_category.
              field_0 = *(undefined4 *)&(pSearchByCategory->ROI_Search_category_key).field_0;
            *(undefined4 *)((int)&(pTVar1->searchResult).roi_search_category.field_0 + 4) =
                 *(undefined4 *)((int)&(pSearchByCategory->ROI_Search_category_key).field_0 + 4);
            (pTVar1->searchResult).roi_search_category.field_1 =
                 (pSearchByCategory->ROI_Search_category_key).field_1;
            bVar2 = IsCategoryHasSocket(this,(uint)FindByCategory::lexical_block_0::p_parameter->
                                                   categoryStart);
            if (bVar2) {
              FindByCategory::lexical_block_0::p_parameter->upgradeStart = '\x01';
              FindByCategory::lexical_block_0::p_parameter->upgradeEnd = '\x01';
            }
            bVar2 = IsSpecificRarity(this,FindByCategory::lexical_block_0::p_parameter->rarity);
            if (bVar2) {
              bVar2 = IsSpecificLv(this,FindByCategory::lexical_block_0::p_parameter);
              if (bVar2) {
                local_10 = SearchByCategoryRarityUpgradeLv
                                     (this,FindByCategory::lexical_block_0::p_parameter,
                                      &this->mCategoryRarityUpgradeLvContainer);
              }
              else {
                local_10 = SearchByCategoryRarityUpgrade
                                     (this,FindByCategory::lexical_block_0::p_parameter,
                                      &this->mCategoryRarityUpgradeContainer);
              }
            }
            else {
              bVar2 = IsSpecificLv(this,FindByCategory::lexical_block_0::p_parameter);
              if (bVar2) {
                local_10 = SearchByCategoryUpgradeLv
                                     (this,FindByCategory::lexical_block_0::p_parameter,
                                      &this->mCategoryUpgradeLvContainer);
              }
              else {
                local_10 = SearchByCategoryUpgrade
                                     (this,FindByCategory::lexical_block_0::p_parameter,
                                      &this->mCategoryUpgradeContainer);
              }
            }
            if (local_10 == 0) {
              *pNumberOfFound =
                   (FindByCategory::lexical_block_0::p_parameter->searchResult).numberOfFound;
              *pTotalNumberOfFound =
                   (FindByCategory::lexical_block_0::p_parameter->searchResult).totalNumberOfFound;
              local_10 = 0;
            }
          }
          else {
            local_10 = 0x1b;
          }
        }
        else {
          local_10 = 0x33;
        }
      }
      else {
        local_10 = 0x1c;
      }
    }
    else {
      local_10 = 0x1a;
    }
  }
  else {
    local_10 = 0x19;
  }
  return local_10;
}

// Address: 0x80836be
// Name: Search::GetRegisteredInfo
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:2066
// Evidence: ev_14bc26317f83b991c15d0dd770de8757842dee219efcf1c1edc192617e242b40
/* DWARF original prototype: DWORD GetRegisteredInfo(Search * this, __int64 auctionId, ulong *
   pItemId, BYTE * pUpgrade, BYTE * pRefine) */

DWORD __thiscall
Search::GetRegisteredInfo
          (Search *this,__int64 auctionId,ulong *pItemId,BYTE *pUpgrade,BYTE *pRefine)

{
  bool bVar1;
  uchar uVar2;
  pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*> *ppVar3;
  ulong uVar4;
  DWORD DVar5;
  undefined1 local_20 [8];
  AuctionDictionaryData *local_18;
  _Base_ptr local_14;
  
                    /* Unresolved local var: AuctionDictionaryData * p_auction_dictionary_data@[???]
                       Unresolved local var: AuctionDictionary * p_auction_dictionary@[???]
                       Unresolved local var: int result@[???]
                       Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                       iter@[???] */
  local_14 = (_Base_ptr)&this->mpAuction->mAuctionDic;
  std::
  map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
  ::find((map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
          *)local_20,(ulonglong *)&(this->mpAuction->mAuctionDic).mAuctionDicTable);
  std::
  map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
  ::end((map<long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*,_std::less<long_long_unsigned_int>,_std::allocator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>_>
         *)(local_20 + 4));
  bVar1 = std::
          _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
          ::operator!=((_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                        *)local_20,
                       (_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                        *)(local_20 + 4));
  if (bVar1) {
    ppVar3 = std::
             _Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
             ::operator->((_Rb_tree_iterator<std::pair<const_long_long_unsigned_int,_AuctionDictionary::AuctionDictionaryData*>_>
                           *)local_20);
    local_18 = ppVar3->second;
    if (local_18 == (AuctionDictionaryData *)0x0) {
      DVar5 = 0x24;
    }
    else {
      uVar4 = DnfItemInfo::GetItemId(&local_18->item_info);
      *pItemId = uVar4;
      uVar2 = DnfItemInfo::GetUpgradeValue(&local_18->item_info);
      *pUpgrade = uVar2;
      uVar2 = UpgradeSeparateInfo::GetUpgradeSeparate(&(local_18->item_info).separate_info);
      *pRefine = uVar2;
      DVar5 = 0;
    }
  }
  else {
    DVar5 = 0x24;
  }
  return DVar5;
}

// Address: 0x8083790
// Name: Search::Delete
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:2104
// Evidence: ev_d6111ffae43dfd3b241c47f306f64e04fa3dbef928f86c365fc01fbcae902254
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: DWORD Delete(Search * this, __int64 auctionId) */

DWORD __thiscall Search::Delete(Search *this,__int64 auctionId)

{
  ulong uVar1;
  undefined4 uVar2;
  __int64 _Var3;
  TraceLog *pTVar4;
  STItemInfo *pItemInfo;
  DWORD DVar5;
  bool hasSocket;
  BYTE local_26;
  BYTE local_25;
  ulong local_24;
  DWORD local_20;
  
                    /* Unresolved local var: int result@[???]
                       Unresolved local var: ulong itemId@[???]
                       Unresolved local var: BYTE upgrade@[???]
                       Unresolved local var: BYTE refine@[???] */
  memset(&Delete::lexical_block_0::search_regist_parameter,0,0x20);
  local_20 = GetRegisteredInfo(this,auctionId,&local_24,&local_25,&local_26);
  if (local_20 == 0) {
    hasSocket = local_25 != '\0';
    pItemInfo = Auction::GetItemInfo(this->mpAuction,local_24);
    local_20 = SetOperateParameter(this,Delete::lexical_block_0::p_parameter,local_24,local_25,
                                   auctionId,pItemInfo,STATE_DELETE,hasSocket,0,local_26);
    if (local_20 == 0) {
      local_20 = OperateByItemIdUpgrade
                           (this,Delete::lexical_block_0::p_parameter,&this->mItemIdUpgradeContainer
                           );
      DVar5 = OperateByCategoryRarityUpgradeLv
                        (this,Delete::lexical_block_0::p_parameter,
                         &this->mCategoryRarityUpgradeLvContainer);
      local_20 = DVar5 + local_20;
      DVar5 = OperateByCategoryRarityUpgrade
                        (this,Delete::lexical_block_0::p_parameter,
                         &this->mCategoryRarityUpgradeContainer);
      local_20 = DVar5 + local_20;
      DVar5 = OperateByCategoryUpgradeLv
                        (this,Delete::lexical_block_0::p_parameter,
                         &this->mCategoryUpgradeLvContainer);
      local_20 = DVar5 + local_20;
      DVar5 = OperateByCategoryUpgrade
                        (this,Delete::lexical_block_0::p_parameter,&this->mCategoryUpgradeContainer)
      ;
      local_20 = DVar5 + local_20;
    }
    else {
      uVar1 = Delete::lexical_block_0::p_parameter->itemId;
      _Var3 = Delete::lexical_block_0::p_parameter->auctionId;
      uVar2 = *(undefined4 *)((int)&Delete::lexical_block_0::p_parameter->auctionId + 4);
      pTVar4 = nsl::G_TraceLog();
      nsl::TraceLog::sysLog
                (pTVar4,7,
                 "Search::Delete SetOperateParameter error(insert auction_id:%llu, itemdId:%u), (delete auction_id:%llu, itemdId:%u) result:%d"
                 ,(undefined4)auctionId,auctionId._4_4_,local_24,(int)_Var3,uVar2,uVar1,local_20);
    }
  }
  else {
    pTVar4 = nsl::G_TraceLog();
    nsl::TraceLog::sysLog
              (pTVar4,7,"Search::Delete GetRegisteredInfo error(insert auction_id:%llu) result:%d",
               (undefined4)auctionId,auctionId._4_4_,local_20);
  }
  return local_20;
}

// Address: 0x80839ea
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:2160
// Evidence: ev_6f28b37829e9b630b9e3a4cca26647731cfc96fb67414dcae78bf9e837fd2430
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
    if (nsl::GlobalInstance<Auction>::sync == '\0') {
      nsl::GlobalInstance<Auction>::sync = '\x01';
      nsl::TThreadLock<nsl::ThreadLock_linux>::TThreadLock(&nsl::GlobalInstance<Auction>::sync);
      __cxa_atexit(nsl::TThreadLock<nsl::ThreadLock_linux>::~TThreadLock,
                   &nsl::GlobalInstance<Auction>::sync,&__dso_handle);
    }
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

// Address: 0x8083aac
// Name: _GLOBAL__I__ZN6SearchC2Ev
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/auction/dictionary/Search.cpp:2160
// Evidence: ev_ebfa16634eeae5138364c68974fb97bbe74a7a617a1aea8be42281ec959502ba
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN6SearchC2Ev(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

