/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x807b3ec
// Name: AvatarVariation::colorRGB::colorRGB
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../../DNFShared/GameScript/RDARScriptAvatarColorInfo.cpp:26
// Evidence: ev_6c09414446e880529cffd82ca92395397a3a7b78f4556e828950942b7164509a
/* DWARF original prototype: void colorRGB(colorRGB * this) */

void __thiscall AvatarVariation::colorRGB::colorRGB(colorRGB *this)

{
  this->red = 0xff;
  this->green = 0xff;
  this->blue = 0xff;
  return;
}

// Address: 0x807b406
// Name: AvatarVariation::colorRGB::operator==
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../../DNFShared/GameScript/RDARScriptAvatarColorInfo.cpp:32
// Evidence: ev_d7ccdb3b5f7cbf2571211e70290d0f62033e489ce026cdf68747409e0e9a22b2
/* DWARF original prototype: bool operator==(colorRGB * this, colorRGB * rhs) */

bool __thiscall AvatarVariation::colorRGB::operator==(colorRGB *this,colorRGB *rhs)

{
  bool bVar1;
  
  if (((this->red == rhs->red) && (this->green == rhs->green)) && (this->blue == rhs->blue)) {
    bVar1 = true;
  }
  else {
    bVar1 = false;
  }
  return bVar1;
}

// Address: 0x807b44b
// Name: AvatarVariation::bracketTrim
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../../DNFShared/GameScript/RDARScriptAvatarColorInfo.cpp:46
// Evidence: ev_6385f68caa03a02e1a11b4c3816f0c87ca06f049da3299fb75718defa09dcd69
void AvatarVariation::bracketTrim(char *data,char type,char changeType)

{
  int local_8;
  
                    /* Unresolved local var: int i@[???] */
  local_8 = 0;
  while( true ) {
    if (data[local_8] == '\0') {
      return;
    }
    if (data[local_8] == type) break;
    local_8 = local_8 + 1;
  }
  data[local_8] = changeType;
  return;
}

// Address: 0x807b49a
// Name: AvatarVariation::Parse_Table
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../../DNFShared/GameScript/RDARScriptAvatarColorInfo.cpp:60
// Evidence: ev_e6676f64040612b6a6c3cfc8f6dd04387ae1180360f6104dd4a37250ed16a44d
bool AvatarVariation::Parse_Table
               (char *in_pcReadData,int iLineCount,AvatarColorInfo *avatarColorInfo)

{
  int iVar1;
  bool bVar2;
  ColorNameMap *__x;
  tstring local_64;
  int local_60;
  colorRGB local_5b;
  char *local_58;
  char *local_54;
  char *local_50;
  char *local_4c;
  char *local_48;
  undefined1 local_40 [16];
  pair<int,_AvatarVariation::colorRGB> local_30;
  undefined1 local_28 [16];
  pair<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> local_18;
  undefined4 local_10;
  
                    /* Unresolved local var: int AVATAR_COLOR_SCRIPT@[???]
                       Unresolved local var: char *[6] pcColumn_Arg@[???] */
  local_10 = 5;
  if (((*in_pcReadData == '#') || (*in_pcReadData == '/')) || (*in_pcReadData == '[')) {
    bVar2 = false;
  }
  else {
    iVar1 = DNFFLib::ExplodeString(in_pcReadData," \t\r\n\"",&local_58,5);
    if ((iVar1 == 5) && (iLineCount < 0xff)) {
                    /* Unresolved local var: colorRGB temColor@[???]
                       Unresolved local var: int intData@[???]
                       Unresolved local var: tstring name@[???] */
      colorRGB::colorRGB(&local_5b);
      local_60 = 0;
      std::string::string(&local_64);
      local_60 = atoi(local_58);
      iVar1 = atoi(local_54);
      local_5b.red = (byte)iVar1;
      iVar1 = atoi(local_50);
      local_5b.green = (byte)iVar1;
      iVar1 = atoi(local_4c);
      local_5b.blue = (byte)iVar1;
      bracketTrim(local_48,'`','(');
      bracketTrim(local_48,'`',')');
                    /* try { // try from 0807b5a6 to 0807b60d has its CatchHandler @ 0807b696 */
      std::string::operator=(&local_64,local_48);
      std::make_pair<int&,_AvatarVariation::colorRGB&>(&local_30,&local_60,&local_5b);
      std::pair<const_int,_AvatarVariation::colorRGB>::pair<int,_AvatarVariation::colorRGB>
                ((pair<const_int,_AvatarVariation::colorRGB> *)(local_40 + 8),&local_30);
      std::
      map<int,_AvatarVariation::colorRGB,_std::less<int>,_std::allocator<std::pair<const_int,_AvatarVariation::colorRGB>_>_>
      ::insert((map<int,_AvatarVariation::colorRGB,_std::less<int>,_std::allocator<std::pair<const_int,_AvatarVariation::colorRGB>_>_>
                *)local_40,(pair<const_int,_AvatarVariation::colorRGB> *)avatarColorInfo);
      std::make_pair<int&,_std::tstring&>(&local_18,&local_60,&local_64);
                    /* try { // try from 0807b61e to 0807b622 has its CatchHandler @ 0807b664 */
      std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
      ::pair<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
                ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
                  *)(local_28 + 8),&local_18);
      __x = &avatarColorInfo->avatarColorNameMap;
                    /* try { // try from 0807b63a to 0807b63e has its CatchHandler @ 0807b64f */
      std::
      map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
      ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
                *)local_28,
               (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
                *)__x);
                    /* try { // try from 0807b648 to 0807b64c has its CatchHandler @ 0807b664 */
      std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
      ::~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
               *)(local_28 + 8),(int)__x);
                    /* try { // try from 0807b67f to 0807b683 has its CatchHandler @ 0807b696 */
      std::pair<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::~pair
                (&local_18,(int)__x);
      bVar2 = true;
      std::string::~string(&local_64);
    }
    else {
      bVar2 = false;
    }
  }
  return bVar2;
}

// Address: 0x807b6c2
// Name: AvatarVariation::importAvatarColorVariation
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../../DNFShared/GameScript/RDARScriptAvatarColorInfo.cpp:94
// Evidence: ev_aa2a801ccc76b2eb06c223431d26f59ca1b0776db2dd7b79af043121dd0438c4
bool AvatarVariation::importAvatarColorVariation(AvatarColorInfo *avatarColorInfo)

{
  bool bVar1;
  int iVar2;
  char *pcVar3;
  char local_414 [1024];
  int local_14;
  FILE *local_10;
  
                    /* Unresolved local var: int iParseCount@[???]
                       Unresolved local var: FILE * pFile@[???]
                       Unresolved local var: char[1024] cReadData@[???] */
  local_14 = 0;
  local_10 = fopen("AvatarColorVariation.etc","rb");
  if (local_10 == (FILE *)0x0) {
    bVar1 = false;
  }
  else {
    std::
    map<int,_AvatarVariation::colorRGB,_std::less<int>,_std::allocator<std::pair<const_int,_AvatarVariation::colorRGB>_>_>
    ::clear(&avatarColorInfo->avatarColorMap);
    while( true ) {
      iVar2 = feof(local_10);
      if ((iVar2 == 0) && (pcVar3 = fgets(local_414,0x400,local_10), pcVar3 != (char *)0x0)) {
        bVar1 = true;
      }
      else {
        bVar1 = false;
      }
      if (!bVar1) break;
      if ((local_414[0] != '#') && (local_414[0] != '/')) {
        if (0xfe < local_14) {
          return false;
        }
        bVar1 = Parse_Table(local_414,local_14,avatarColorInfo);
        if (bVar1) {
          local_14 = local_14 + 1;
        }
      }
    }
    fclose(local_10);
    bVar1 = true;
  }
  return bVar1;
}

// Address: 0x807b7b1
// Name: AvatarVariation::getAvatarColorInfoInst
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../../DNFShared/GameScript/RDARScriptAvatarColorInfo.cpp:181
// Evidence: ev_343c99c823501a9342caeecce3dd1985a35bb1681f3eac953b06f990400fa736
AvatarColorInfo * AvatarVariation::getAvatarColorInfoInst(void)

{
  bool bVar1;
  int iVar2;
  AvatarColorInfo *pAVar3;
  
                    /* Unresolved local var: bool bResult@[???] */
  if (getAvatarColorInfoInst()::s_avatarColorInfo == '\0') {
    iVar2 = __cxa_guard_acquire(&getAvatarColorInfoInst()::s_avatarColorInfo);
    if (iVar2 != 0) {
                    /* try { // try from 0807b7e7 to 0807b7eb has its CatchHandler @ 0807b817 */
      AvatarColorInfo::AvatarColorInfo(&getAvatarColorInfoInst::lexical_block_0::s_avatarColorInfo);
      __cxa_guard_release(&getAvatarColorInfoInst()::s_avatarColorInfo);
      __cxa_atexit(AvatarColorInfo::~AvatarColorInfo,
                   &getAvatarColorInfoInst::lexical_block_0::s_avatarColorInfo,&__dso_handle);
    }
  }
  bVar1 = importAvatarColorVariation(&getAvatarColorInfoInst::lexical_block_0::s_avatarColorInfo);
  if (bVar1) {
    pAVar3 = &getAvatarColorInfoInst::lexical_block_0::s_avatarColorInfo;
  }
  else {
    pAVar3 = (AvatarColorInfo *)0x0;
  }
  return pAVar3;
}

// Address: 0x807b860
// Name: AvatarVariation::getAvatarColorValue
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../../DNFShared/GameScript/RDARScriptAvatarColorInfo.cpp:191
// Evidence: ev_37003da84fdcbcec3c6daca23d951e5b2da105e7d285ba692d69670a50899f10
colorRGB * AvatarVariation::getAvatarColorValue(colorRGB *__return_storage_ptr__,int index)

{
  byte bVar1;
  bool bVar2;
  pair<const_int,_AvatarVariation::colorRGB> *ppVar3;
  _Rb_tree_const_iterator<std::pair<const_int,_AvatarVariation::colorRGB>_> local_20;
  _Rb_tree_iterator<std::pair<const_int,_AvatarVariation::colorRGB>_> local_1c;
  _Rb_tree_const_iterator<std::pair<const_int,_AvatarVariation::colorRGB>_> local_18;
  _Rb_tree_iterator<std::pair<const_int,_AvatarVariation::colorRGB>_> local_14;
  AvatarColorInfo *local_10;
  
                    /* Unresolved local var: AvatarColorMap * tempMap@[???]
                       Unresolved local var:
                       _Rb_tree_const_iterator<std::pair<const_int,_AvatarVariation::colorRGB>_>
                       itr@[???] */
  local_10 = getAvatarColorInfoInst();
  if (local_10 == (AvatarColorInfo *)0x0) {
    colorRGB::colorRGB(__return_storage_ptr__);
  }
  else {
    std::
    map<int,_AvatarVariation::colorRGB,_std::less<int>,_std::allocator<std::pair<const_int,_AvatarVariation::colorRGB>_>_>
    ::find((map<int,_AvatarVariation::colorRGB,_std::less<int>,_std::allocator<std::pair<const_int,_AvatarVariation::colorRGB>_>_>
            *)&local_1c,(int *)local_10);
    std::_Rb_tree_const_iterator<std::pair<const_int,_AvatarVariation::colorRGB>_>::
    _Rb_tree_const_iterator(&local_20,&local_1c);
    std::
    map<int,_AvatarVariation::colorRGB,_std::less<int>,_std::allocator<std::pair<const_int,_AvatarVariation::colorRGB>_>_>
    ::end((map<int,_AvatarVariation::colorRGB,_std::less<int>,_std::allocator<std::pair<const_int,_AvatarVariation::colorRGB>_>_>
           *)&local_14);
    std::_Rb_tree_const_iterator<std::pair<const_int,_AvatarVariation::colorRGB>_>::
    _Rb_tree_const_iterator(&local_18,&local_14);
    bVar2 = std::_Rb_tree_const_iterator<std::pair<const_int,_AvatarVariation::colorRGB>_>::
            operator!=(&local_20,&local_18);
    if (bVar2) {
      ppVar3 = std::_Rb_tree_const_iterator<std::pair<const_int,_AvatarVariation::colorRGB>_>::
               operator->(&local_20);
      bVar1 = (ppVar3->second).green;
      __return_storage_ptr__->red = (ppVar3->second).red;
      __return_storage_ptr__->green = bVar1;
      __return_storage_ptr__->blue = (ppVar3->second).blue;
    }
    else {
      colorRGB::colorRGB(__return_storage_ptr__);
    }
  }
  return __return_storage_ptr__;
}

// Address: 0x807b934
// Name: AvatarVariation::isEnAbleColorKey
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../../DNFShared/GameScript/RDARScriptAvatarColorInfo.cpp:204
// Evidence: ev_9e2b99e3b8e0d489191199add790ddf51d6d151d9ccd6ca374a76b0f0a47fbd8
bool AvatarVariation::isEnAbleColorKey(colorRGB *checkColor)

{
  bool bVar1;
  colorRGB local_f [3];
  
  getAvatarColorValue(local_f,0);
  bVar1 = colorRGB::operator==(checkColor,local_f);
  return !bVar1;
}

// Address: 0x807b974
// Name: AvatarVariation::getAvatarColorName
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../../DNFShared/GameScript/RDARScriptAvatarColorInfo.cpp:212
// Evidence: ev_5d71ce888e4b25c5271c514b696b5a8ec20a86f13a68229c5fbaa4214bac9d08
/* WARNING: Type propagation algorithm not settling */

NCHAR * AvatarVariation::getAvatarColorName(int index)

{
  bool bVar1;
  NCHAR *pNVar2;
  AvatarColorInfo *pAVar3;
  _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  local_20;
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  local_1c;
  
                    /* Unresolved local var: ColorNameMap * tempMap@[???]
                       Unresolved local var:
                       _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
                       itr@[???] */
  if ((index < 0) || (0x1ff < index)) {
    pNVar2 = (NCHAR *)0x0;
  }
  else {
    pAVar3 = getAvatarColorInfoInst();
    local_1c._M_t._M_impl._M_header._M_left = (_Base_ptr)&pAVar3->avatarColorNameMap;
    if (local_1c._M_t._M_impl._M_header._M_left == (_Base_ptr)0x0) {
      pNVar2 = (NCHAR *)0x0;
    }
    else {
      std::
      map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
      ::find(&local_1c,(int *)local_1c._M_t._M_impl._M_header._M_left);
      std::
      _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
      ::_Rb_tree_const_iterator
                (&local_20,
                 (_Rb_tree_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
                  *)&local_1c);
      std::
      map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
      ::end((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
             *)&local_1c._M_t._M_impl._M_header._M_parent);
      std::
      _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
      ::_Rb_tree_const_iterator
                ((_Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
                  *)&local_1c._M_t._M_impl._M_header,
                 (_Rb_tree_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
                  *)&local_1c._M_t._M_impl._M_header._M_parent);
      bVar1 = std::
              _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
              ::operator!=(&local_20,
                           (_Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
                            *)&local_1c._M_t._M_impl._M_header);
      if (bVar1) {
        std::
        _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
        ::operator->(&local_20);
        pNVar2 = (NCHAR *)std::string::c_str();
      }
      else {
        pNVar2 = (NCHAR *)0x0;
      }
    }
  }
  return pNVar2;
}

// Address: 0x807ba3a
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../../DNFShared/GameScript/RDARScriptAvatarColorInfo.cpp:225
// Evidence: ev_01ab3f9f3f4103861c44794e6eb0dcb233844fb35ad27216e267b03b17743a2c
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
  }
  return;
}

// Address: 0x807ba7a
// Name: _GLOBAL__I__ZN15AvatarVariation8colorRGBC2Ev
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../../DNFShared/GameScript/RDARScriptAvatarColorInfo.cpp:225
// Evidence: ev_90e6707f15e79cb2945f4d62a6ded658b09437436fcbf40a650e117b4095384d
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I__ZN15AvatarVariation8colorRGBC2Ev(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

