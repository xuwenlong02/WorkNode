/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x807c9a4
// Name: NextToken
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../../DNFShared/GameScript/RDARScriptItemInfo.cpp:18
// Evidence: ev_ba775c4695403533275dd3960361c8940680c525cbaeec806e6b149d32b7286c
char * NextToken(char **ppszBuff,char chStringMark,char chDelimiter)

{
  bool bVar1;
  char *local_10;
  
                    /* Unresolved local var: bool bDelSkip@[???]
                       Unresolved local var: char * ptr@[???] */
  bVar1 = false;
  local_10 = NextToken::lexical_block_0::s_szBuff;
  memset(NextToken::lexical_block_0::s_szBuff,0,0x400);
  while (**ppszBuff != '\0') {
    if (**ppszBuff < '\0') {
      *local_10 = **ppszBuff;
      *ppszBuff = *ppszBuff + 1;
      local_10[1] = **ppszBuff;
      local_10 = local_10 + 2;
      *ppszBuff = *ppszBuff + 1;
    }
    else {
      if (**ppszBuff == chStringMark) {
        bVar1 = (bool)(bVar1 ^ 1);
      }
      else {
        if ((!bVar1) && (**ppszBuff == chDelimiter)) break;
        *local_10 = **ppszBuff;
        local_10 = local_10 + 1;
      }
      *ppszBuff = *ppszBuff + 1;
    }
  }
  if (**ppszBuff != '\0') {
    *ppszBuff = *ppszBuff + 1;
  }
  return NextToken::lexical_block_0::s_szBuff;
}

// Address: 0x807caae
// Name: CNRDItemInfoList::CNRDItemInfoList
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../../DNFShared/GameScript/RDARScriptItemInfo.cpp:67
// Evidence: ev_8ca6217e6a51a18dc7612b446216a4bfc42c84c2bca93e0b81bfc331aa8dfca0
/* DWARF original prototype: void CNRDItemInfoList(CNRDItemInfoList * this) */

void __thiscall CNRDItemInfoList::CNRDItemInfoList(CNRDItemInfoList *this)

{
  this->_vptr_CNRDItemInfoList = (_func_int_varargs **)&PTR__CNRDItemInfoList_0815b220;
  std::
  map<int,_CNRDItemInfoList::STItemInfo*,_std::less<int>,_std::allocator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>_>
  ::map(&this->itemInfoMap_);
  return;
}

// Address: 0x807cace
// Name: CNRDItemInfoList::~CNRDItemInfoList
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../../DNFShared/GameScript/RDARScriptItemInfo.cpp:71
// Evidence: ev_562e82d9e083976764a0e638d13f0ced222ece1d52d96a4d364f82e8e6888957
/* WARNING: Removing unreachable block (ram,0x0807cb21) */
/* DWARF original prototype: void ~CNRDItemInfoList(CNRDItemInfoList * this, int __in_chrg) */

void __thiscall CNRDItemInfoList::~CNRDItemInfoList(CNRDItemInfoList *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  this->_vptr_CNRDItemInfoList = (_func_int_varargs **)&PTR__CNRDItemInfoList_0815b220;
                    /* try { // try from 0807cae5 to 0807cae9 has its CatchHandler @ 0807caec */
  Clear(this);
  std::
  map<int,_CNRDItemInfoList::STItemInfo*,_std::less<int>,_std::allocator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>_>
  ::~map(&this->itemInfoMap_,in_stack_ffffffe8);
  return;
}

// Address: 0x807cb34
// Name: CNRDItemInfoList::~CNRDItemInfoList
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../../DNFShared/GameScript/RDARScriptItemInfo.cpp:71
// Evidence: ev_ec6124e30f366612415970ede6655822c8d32ba2ff92fc77d95260ca491c2314
/* DWARF original prototype: void ~CNRDItemInfoList(CNRDItemInfoList * this, int __in_chrg) */

void __thiscall CNRDItemInfoList::~CNRDItemInfoList(CNRDItemInfoList *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
  ~CNRDItemInfoList(this,in_stack_ffffffe8);
  operator_delete(this);
  return;
}

// Address: 0x807cb52
// Name: findFileWithServerTokenInAuction
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../../DNFShared/GameScript/RDARScriptItemInfo.cpp:198
// Evidence: ev_f7e1b9e54bbd86c62de66cc1085cad16bda71123b5151a66331c0ed0192e1741
bool findFileWithServerTokenInAuction(TCHAR *fullPath)

{
  char *pcVar1;
  int iVar2;
  bool bVar3;
  int *piVar4;
  undefined1 local_28 [4];
  char local_24 [7];
  allocator<char> local_1d;
  string local_1c;
  string local_18;
  undefined4 local_14;
  int local_10;
  
  piVar4 = (int *)&stack0xffffffc4;
                    /* Unresolved local var: int MAX_PATH_@[???]
                       Unresolved local var: tstring fullPathStr@[???]
                       Unresolved local var: tstring newFullPathStr@[???]
                       Unresolved local var: int endIndex@[???] */
  local_14 = 0x104;
  std::allocator<char>::allocator();
                    /* try { // try from 0807cb80 to 0807cb84 has its CatchHandler @ 0807cb87 */
  std::string::string(local_24,fullPath,(allocator *)&local_1d);
  std::allocator<char>::~allocator(&local_1d);
                    /* try { // try from 0807cbb3 to 0807cbb7 has its CatchHandler @ 0807cd6b */
  std::string::string(local_28);
                    /* try { // try from 0807cbce to 0807cc29 has its CatchHandler @ 0807cd49 */
  local_10 = std::string::find_last_of(local_24,0x815acc0);
  if (local_10 == -1) {
    local_10 = std::string::find_last_of(local_24,0x815acc2);
  }
  if (local_10 != -1) {
    std::string::substr((uint)&local_1c,(uint)local_24);
                    /* try { // try from 0807cc3a to 0807cc3e has its CatchHandler @ 0807cc41 */
    std::string::operator=(local_28,&local_1c);
                    /* try { // try from 0807cc5f to 0807cca3 has its CatchHandler @ 0807cd49 */
    std::string::~string(&local_1c);
    std::string::operator+=(local_28,"(R)");
    std::string::size();
    std::string::substr((uint)&local_18,(uint)local_24);
    piVar4 = (int *)&stack0xffffffbc;
                    /* try { // try from 0807ccb4 to 0807ccb8 has its CatchHandler @ 0807ccbb */
    std::string::operator+=(local_28,&local_18);
                    /* try { // try from 0807ccd6 to 0807cd41 has its CatchHandler @ 0807cd49 */
    std::string::~string(&local_18);
    pcVar1 = (char *)std::string::c_str();
    ss_strcpy(fullPath,0x104,pcVar1);
    iVar2 = access(fullPath,0);
    if (iVar2 == 0) {
      bVar3 = true;
      piVar4 = (int *)&stack0xffffffbc;
      goto LAB_0807cd5e;
    }
    pcVar1 = (char *)std::string::c_str();
    ss_strcpy(fullPath,0x104,pcVar1);
  }
  bVar3 = false;
LAB_0807cd5e:
  *piVar4 = (int)local_28;
                    /* try { // try from 0807cd64 to 0807cd68 has its CatchHandler @ 0807cd6b */
  piVar4[-1] = 0x807cd69;
  std::string::~string((void *)*piVar4);
  *piVar4 = (int)local_24;
  piVar4[-1] = 0x807cd91;
  std::string::~string((void *)*piVar4);
  return bVar3;
}

// Address: 0x807cd9e
// Name: CNRDItemInfoList::Load
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../../DNFShared/GameScript/RDARScriptItemInfo.cpp:285
// Evidence: ev_35cd294057167bed4f92a75102a72aefbc44fc6166c0b7cc2618c3f956bded48
/* WARNING: Type propagation algorithm not settling */
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: bool Load(CNRDItemInfoList * this, TCHAR * szFilePath, ConvertFunction
   convertor) */

bool __thiscall
CNRDItemInfoList::Load(CNRDItemInfoList *this,TCHAR *szFilePath,ConvertFunction convertor)

{
  bool bVar1;
  size_t sVar2;
  STItemInfo *pSVar3;
  ENUM_RARITY EVar4;
  char *pcVar5;
  int iVar6;
  undefined4 *puVar7;
  byte bVar8;
  char local_669 [1025];
  char local_268 [260];
  char local_164 [256];
  STItemInfo *local_64;
  char *local_60;
  undefined1 local_5c [16];
  pair<int,_CNRDItemInfoList::STItemInfo*> local_4c;
  undefined4 local_44;
  FILE *local_40;
  undefined1 local_39;
  int local_38;
  uint local_34;
  char *local_30;
  char *local_2c;
  char *local_28;
  char *local_24;
  int local_20;
  
  bVar8 = 0;
                    /* Unresolved local var: int MAX_PATH_@[???]
                       Unresolved local var: TCHAR[260] newFilePath@[???]
                       Unresolved local var: FILE * pFile@[???]
                       Unresolved local var: bool result@[???]
                       Unresolved local var: int intData@[???]
                       Unresolved local var: char[1024] szLineBuff@[???]
                       Unresolved local var: int fileSize@[???]
                       Unresolved local var: char * pTotalBuffer@[???]
                       Unresolved local var: char * pTotalPtr@[???] */
  local_44 = 0x104;
  if (szFilePath == (TCHAR *)0x0) {
    local_39 = 0;
  }
  else {
    ss_strcpy(local_268,0x104,szFilePath);
    findFileWithServerTokenInAuction(local_268);
    local_40 = fopen(local_268,"rb");
    if (local_40 == (FILE *)0x0) {
      local_39 = 0;
    }
    else {
      local_39 = 1;
      local_38 = 0;
      puVar7 = (undefined4 *)((int)local_669 + 1);
      for (iVar6 = 0x100; iVar6 != 0; iVar6 = iVar6 + -1) {
        *puVar7 = 0;
        puVar7 = puVar7 + (uint)bVar8 * -2 + 1;
      }
      local_34 = 0;
      fseek(local_40,0,2);
      local_34 = ftell(local_40);
      fseek(local_40,0,0);
      local_30 = operator_new__(local_34);
      fread(local_30,1,local_34,local_40);
      local_2c = local_30;
      while( true ) {
        while( true ) {
          if ((*local_2c == '\0') || ((int)local_34 <= (int)local_2c - (int)local_30)) {
            bVar1 = false;
          }
          else {
            bVar1 = true;
          }
          if (!bVar1) goto LAB_0807d224;
                    /* Unresolved local var: char * pLineBuffPtr@[???]
                       Unresolved local var: char * pszStr@[???]
                       Unresolved local var: char * pszToken@[???]
                       Unresolved local var: STItemInfo * pItemInfo@[???]
                       Unresolved local var: char[256] localeName@[???] */
          local_28 = (char *)((int)local_669 + 1);
          for (; *local_2c != '\n'; local_2c = local_2c + 1) {
            *local_28 = *local_2c;
            local_28 = local_28 + 1;
          }
          local_2c = local_2c + 1;
          *local_28 = '\0';
          local_28 = local_28 + -1;
          if (*local_28 == '\r') {
            *local_28 = '\0';
          }
          sVar2 = strlen((char *)((int)local_669 + 1));
          if (1 < sVar2) break;
          memset((void *)((int)local_669 + 1),0,0x400);
        }
        local_24 = (char *)0x0;
        local_60 = (char *)((int)local_669 + 1);
        pSVar3 = operator_new(0x24);
                    /* try { // try from 0807cf5f to 0807cf63 has its CatchHandler @ 0807cf66 */
        STItemInfo::STItemInfo(pSVar3);
        local_64 = pSVar3;
        if (pSVar3 == (STItemInfo *)0x0) break;
        local_24 = NextToken(&local_60,'`',' ');
        pSVar3 = local_64;
        iVar6 = atoi(local_24);
        pSVar3->nItemIndex_ = iVar6;
        local_24 = NextToken(&local_60,'`',' ');
        pSVar3 = local_64;
        EVar4 = atoi(local_24);
        pSVar3->rarity_ = EVar4;
                    /* Unresolved local var: int i@[???] */
        for (local_20 = 0; local_20 < 0xb; local_20 = local_20 + 1) {
          local_24 = NextToken(&local_60,'`',' ');
          local_38 = atoi(local_24);
          local_64->xaUsableCharacter_[local_20] = local_38 != 0;
        }
        local_24 = NextToken(&local_60,'`',' ');
        pSVar3 = local_64;
        iVar6 = atoi(local_24);
        pSVar3->nOriginalUsableLevel_ = iVar6;
        pcVar5 = local_164;
        for (iVar6 = 0x40; iVar6 != 0; iVar6 = iVar6 + -1) {
          pcVar5[0] = '\0';
          pcVar5[1] = '\0';
          pcVar5[2] = '\0';
          pcVar5[3] = '\0';
          pcVar5 = pcVar5 + ((uint)bVar8 * -2 + 1) * 4;
        }
        pcVar5 = NextToken(&local_60,'`',' ');
        (*convertor)(pcVar5,local_164);
        std::string::operator=(&local_64->sName_,local_164);
        memset(local_164,0,0x100);
        pcVar5 = NextToken(&local_60,'`',' ');
        (*convertor)(pcVar5,local_164);
        std::string::operator=(&local_64->sEnglishName_,local_164);
        local_24 = NextToken(&local_60,'`',' ');
        pSVar3 = local_64;
        iVar6 = atoi(local_24);
        pSVar3->category_ = (ushort)iVar6;
        pSVar3 = GetItemInfo(this,local_64->nItemIndex_);
        if ((pSVar3 == (STItemInfo *)0x0) && (0 < local_64->nItemIndex_)) {
          std::make_pair<int&,_CNRDItemInfoList::STItemInfo*&>
                    (&local_4c,&local_64->nItemIndex_,&local_64);
          std::pair<const_int,_CNRDItemInfoList::STItemInfo*>::
          pair<int,_CNRDItemInfoList::STItemInfo*>
                    ((pair<const_int,_CNRDItemInfoList::STItemInfo*> *)(local_5c + 8),&local_4c);
          std::
          map<int,_CNRDItemInfoList::STItemInfo*,_std::less<int>,_std::allocator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>_>
          ::insert((map<int,_CNRDItemInfoList::STItemInfo*,_std::less<int>,_std::allocator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>_>
                    *)local_5c,(pair<const_int,_CNRDItemInfoList::STItemInfo*> *)&this->itemInfoMap_
                  );
        }
        memset((void *)((int)local_669 + 1),0,0x400);
      }
      local_39 = 0;
LAB_0807d224:
      if (local_30 != (char *)0x0) {
        operator_delete__(local_30);
      }
      fclose(local_40);
    }
  }
  return (bool)local_39;
}

// Address: 0x807d250
// Name: CNRDItemInfoList::Save
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../../DNFShared/GameScript/RDARScriptItemInfo.cpp:425
// Evidence: ev_c99bcfba35a238b66cb178c781d910acce39bb329d2c070a721f077f478abd25
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: bool Save(CNRDItemInfoList * this, TCHAR * pszFilePath) */

bool __thiscall CNRDItemInfoList::Save(CNRDItemInfoList *this,TCHAR *pszFilePath)

{
  bool bVar1;
  pair<const_int,_CNRDItemInfoList::STItemInfo*> *ppVar2;
  char *pcVar3;
  undefined1 local_24 [8];
  FILE *local_1c;
  _Base_ptr local_18;
  STItemInfo *local_14;
  size_t local_10;
  
                    /* Unresolved local var: FILE * pFile@[???] */
  if (pszFilePath == (TCHAR *)0x0) {
    bVar1 = false;
  }
  else {
    local_1c = fopen(pszFilePath,"w");
    if (local_1c == (FILE *)0x0) {
      bVar1 = false;
    }
    else {
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>
                       it@[???] */
      std::
      map<int,_CNRDItemInfoList::STItemInfo*,_std::less<int>,_std::allocator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>_>
      ::begin((map<int,_CNRDItemInfoList::STItemInfo*,_std::less<int>,_std::allocator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>_>
               *)local_24);
      while( true ) {
        std::
        map<int,_CNRDItemInfoList::STItemInfo*,_std::less<int>,_std::allocator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>_>
        ::end((map<int,_CNRDItemInfoList::STItemInfo*,_std::less<int>,_std::allocator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>_>
               *)(local_24 + 4));
        bVar1 = std::_Rb_tree_iterator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>::
                operator!=((_Rb_tree_iterator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>
                            *)local_24,
                           (_Rb_tree_iterator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>
                            *)(local_24 + 4));
        if (!bVar1) break;
                    /* Unresolved local var: int nIndex@[???]
                       Unresolved local var: STItemInfo * pItemInfo@[???] */
        ppVar2 = std::_Rb_tree_iterator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>::
                 operator->((_Rb_tree_iterator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>
                             *)local_24);
        local_18 = (_Base_ptr)ppVar2->first;
        ppVar2 = std::_Rb_tree_iterator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>::
                 operator->((_Rb_tree_iterator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>
                             *)local_24);
        local_14 = ppVar2->second;
        if (local_14 != (STItemInfo *)0x0) {
          fprintf(local_1c,"%d",local_18);
          fputc(0x20,local_1c);
          fprintf(local_1c,"%d",local_14->rarity_);
          fputc(0x20,local_1c);
                    /* Unresolved local var: int i@[???] */
          for (local_10 = 0; (int)local_10 < 0xb; local_10 = local_10 + 1) {
            fprintf(local_1c,"%d",(uint)(local_14->xaUsableCharacter_[local_10] != false));
            fputc(0x20,local_1c);
          }
          fprintf(local_1c,"%d",local_14->nOriginalUsableLevel_);
          fputc(0x20,local_1c);
          pcVar3 = toMbcs(&local_14->sName_);
          fprintf(local_1c,"`%s`",pcVar3);
          fputc(0x20,local_1c);
          pcVar3 = toMbcs(&local_14->sEnglishName_);
          fprintf(local_1c,"`%s`",pcVar3);
          fputc(0x20,local_1c);
          fprintf(local_1c,"%d",(uint)local_14->category_);
          fputc(10,local_1c);
        }
        std::_Rb_tree_iterator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>::operator++
                  ((_Rb_tree_iterator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_> *)
                   local_24);
      }
      fclose(local_1c);
      bVar1 = true;
    }
  }
  return bVar1;
}

// Address: 0x807d4b2
// Name: CNRDItemInfoList::Clear
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../../DNFShared/GameScript/RDARScriptItemInfo.cpp:488
// Evidence: ev_336d972a066f4276b863c1eef58d6f537e4eb0a1caf3d0dbbd400aa306e27fea
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: void Clear(CNRDItemInfoList * this) */

void __thiscall CNRDItemInfoList::Clear(CNRDItemInfoList *this)

{
  STItemInfo *this_00;
  bool bVar1;
  pair<const_int,_CNRDItemInfoList::STItemInfo*> *ppVar2;
  _Rb_tree_iterator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_> *__x;
  _Rb_tree_iterator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_> local_14;
  _Rb_tree_iterator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_> local_10 [2];
  
                    /* Unresolved local var:
                       _Rb_tree_iterator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>
                       it@[???] */
  std::
  map<int,_CNRDItemInfoList::STItemInfo*,_std::less<int>,_std::allocator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>_>
  ::begin((map<int,_CNRDItemInfoList::STItemInfo*,_std::less<int>,_std::allocator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>_>
           *)&local_14);
  while( true ) {
    std::
    map<int,_CNRDItemInfoList::STItemInfo*,_std::less<int>,_std::allocator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>_>
    ::end((map<int,_CNRDItemInfoList::STItemInfo*,_std::less<int>,_std::allocator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>_>
           *)local_10);
    __x = local_10;
    bVar1 = std::_Rb_tree_iterator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>::operator!=
                      (&local_14,__x);
    if (!bVar1) break;
    ppVar2 = std::_Rb_tree_iterator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>::
             operator->(&local_14);
    if (ppVar2->second != (STItemInfo *)0x0) {
      ppVar2 = std::_Rb_tree_iterator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>::
               operator->(&local_14);
      this_00 = ppVar2->second;
      if (this_00 != (STItemInfo *)0x0) {
        STItemInfo::~STItemInfo(this_00,(int)__x);
        operator_delete(this_00);
      }
      ppVar2 = std::_Rb_tree_iterator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>::
               operator->(&local_14);
      ppVar2->second = (STItemInfo *)0x0;
    }
    std::_Rb_tree_iterator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>::operator++
              (&local_14);
  }
  std::
  map<int,_CNRDItemInfoList::STItemInfo*,_std::less<int>,_std::allocator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>_>
  ::clear(&this->itemInfoMap_);
  return;
}

// Address: 0x807d56e
// Name: CNRDItemInfoList::GetItemInfo
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../../DNFShared/GameScript/RDARScriptItemInfo.cpp:501
// Evidence: ev_745afa95489d6a3093e3d5841f4a3633a090da6ca00de8b6ba11315064d15b4d
/* WARNING: Enum "ENUM_RARITY": Some values do not have unique names */
/* DWARF original prototype: STItemInfo * GetItemInfo(CNRDItemInfoList * this, int nIndex) */

STItemInfo * __thiscall CNRDItemInfoList::GetItemInfo(CNRDItemInfoList *this,int nIndex)

{
  bool bVar1;
  STItemInfo *pSVar2;
  pair<const_int,_CNRDItemInfoList::STItemInfo*> *ppVar3;
  _Rb_tree_const_iterator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_> local_14;
  _Rb_tree_const_iterator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_> local_10 [3];
  
                    /* Unresolved local var:
                       _Rb_tree_const_iterator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>
                       it@[???] */
  std::
  map<int,_CNRDItemInfoList::STItemInfo*,_std::less<int>,_std::allocator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>_>
  ::find((map<int,_CNRDItemInfoList::STItemInfo*,_std::less<int>,_std::allocator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>_>
          *)&local_14,(int *)&this->itemInfoMap_);
  std::
  map<int,_CNRDItemInfoList::STItemInfo*,_std::less<int>,_std::allocator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>_>
  ::end((map<int,_CNRDItemInfoList::STItemInfo*,_std::less<int>,_std::allocator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>_>
         *)local_10);
  bVar1 = std::_Rb_tree_const_iterator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>::
          operator==(&local_14,local_10);
  if (bVar1) {
    pSVar2 = (STItemInfo *)0x0;
  }
  else {
    ppVar3 = std::_Rb_tree_const_iterator<std::pair<const_int,_CNRDItemInfoList::STItemInfo*>_>::
             operator->(&local_14);
    pSVar2 = ppVar3->second;
  }
  return pSVar2;
}

// Address: 0x807d5d8
// Name: CNRDItemInfoList::ConvertAvatarCategory
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../../DNFShared/GameScript/RDARScriptItemInfo.cpp:511
// Evidence: ev_80b639b2213aea593c7ec9d7d5e9b0b3134c98d222fc32f15b245e6f8eaee220
/* DWARF original prototype: ushort ConvertAvatarCategory(CNRDItemInfoList * this, ushort category,
   bool bEmblemAvatar) */

ushort __thiscall
CNRDItemInfoList::ConvertAvatarCategory(CNRDItemInfoList *this,ushort category,bool bEmblemAvatar)

{
  undefined2 local_8;
  
  local_8 = category;
  if ((category < 23000) || (23000 < category)) {
    if ((24999 < category) && (category < 0x61a9)) {
      if (bEmblemAvatar) {
        local_8 = category - 4000;
      }
      else {
        local_8 = category + 0xe0c0;
      }
    }
  }
  else if (bEmblemAvatar) {
    local_8 = category - 4000;
  }
  else {
    local_8 = category + 0xe0c0;
  }
  return local_8;
}

// Address: 0x807d647
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../../DNFShared/GameScript/RDARScriptItemInfo.cpp:544
// Evidence: ev_1453af76470e0e360024bb8ef6bb4ed0b08ab019bbf2a22fd227c42637371e91
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
  }
  return;
}

// Address: 0x807d687
// Name: _GLOBAL__I__Z9NextTokenPPKccc
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../../DNFShared/GameScript/RDARScriptItemInfo.cpp:544
// Evidence: ev_57d5169e6b81a105bf4b901fc8c9e8ccad4f9bfa339ff429f107051b4512f02c
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__Z9NextTokenPPKccc(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

