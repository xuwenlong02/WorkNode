/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x808ee84
// Name: np_server_xml::CServerXml::CServerXml
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/ServerXml.cpp:12
// Evidence: ev_73cfffc2337f041411a3546caebe6e976572585f37448914a3418aeb7f6ad4d6
/* DWARF original prototype: void CServerXml(CServerXml * this) */

void __thiscall np_server_xml::CServerXml::CServerXml(CServerXml *this)

{
  TiXmlDocument::TiXmlDocument(&this->m_cStrDoc);
                    /* try { // try from 0808eea3 to 0808eea7 has its CatchHandler @ 0808ef9a */
  std::string::string(&this->xmlFileName_);
                    /* try { // try from 0808eeb1 to 0808eeb5 has its CatchHandler @ 0808ef82 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::map(&this->m_mapServerStr);
                    /* try { // try from 0808eebf to 0808eec3 has its CatchHandler @ 0808ef6a */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::map(&this->m_mapEventStartStr);
                    /* try { // try from 0808eecf to 0808eed3 has its CatchHandler @ 0808ef52 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::map(&this->m_mapEventEndStr);
                    /* try { // try from 0808eedf to 0808eee3 has its CatchHandler @ 0808ef38 */
  std::map<int,_int,_std::less<int>,_std::allocator<std::pair<const_int,_int>_>_>::map
            (&this->m_map_EventRGBA);
                    /* try { // try from 0808eeef to 0808eef3 has its CatchHandler @ 0808ef1e */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::map(&this->auctionString_);
                    /* try { // try from 0808eefa to 0808eefe has its CatchHandler @ 0808ef04 */
  InitString(this);
  return;
}

// Address: 0x808efc0
// Name: np_server_xml::CServerXml::~CServerXml
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/ServerXml.cpp:18
// Evidence: ev_adc96cbd2b92b177efd7b31886b425ffb2b30ab15dad2180c08bdcd0eb8a4565
/* DWARF original prototype: void ~CServerXml(CServerXml * this, int __in_chrg) */

void __thiscall np_server_xml::CServerXml::~CServerXml(CServerXml *this,int __in_chrg)

{
  int in_stack_ffffffe8;
  
                    /* try { // try from 0808efce to 0808efd2 has its CatchHandler @ 0808efd5 */
  InitString(this);
                    /* try { // try from 0808effa to 0808effe has its CatchHandler @ 0808f001 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::~map(&this->auctionString_,in_stack_ffffffe8);
                    /* try { // try from 0808f026 to 0808f02a has its CatchHandler @ 0808f02d */
  std::map<int,_int,_std::less<int>,_std::allocator<std::pair<const_int,_int>_>_>::~map
            (&this->m_map_EventRGBA,in_stack_ffffffe8);
                    /* try { // try from 0808f052 to 0808f056 has its CatchHandler @ 0808f059 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::~map(&this->m_mapEventEndStr,in_stack_ffffffe8);
                    /* try { // try from 0808f07a to 0808f07e has its CatchHandler @ 0808f081 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::~map(&this->m_mapEventStartStr,in_stack_ffffffe8);
                    /* try { // try from 0808f0a2 to 0808f0a6 has its CatchHandler @ 0808f0a9 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::~map(&this->m_mapServerStr,in_stack_ffffffe8);
                    /* try { // try from 0808f0ca to 0808f0ce has its CatchHandler @ 0808f0d1 */
  std::string::~string(&this->xmlFileName_);
  TiXmlDocument::~TiXmlDocument(&this->m_cStrDoc,in_stack_ffffffe8);
  return;
}

// Address: 0x808f104
// Name: np_server_xml::CServerXml::InitString
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/ServerXml.cpp:25
// Evidence: ev_099dd44318ef1db1401483271f9168c86e74249e682d7530a35fde5936e22f69
/* DWARF original prototype: void InitString(CServerXml * this) */

void __thiscall np_server_xml::CServerXml::InitString(CServerXml *this)

{
  this->m_eCharSet = ENUM_CHARSET_KOR;
  memset(this,0,5);
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::clear(&this->m_mapServerStr);
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::clear(&this->m_mapEventStartStr);
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::clear(&this->m_mapEventEndStr);
  std::map<int,_int,_std::less<int>,_std::allocator<std::pair<const_int,_int>_>_>::clear
            (&this->m_map_EventRGBA);
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::clear(&this->auctionString_);
  return;
}

// Address: 0x808f17e
// Name: np_server_xml::CServerXml::StrLoading
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/ServerXml.cpp:39
// Evidence: ev_801e4ee7fe6113da43f00ed6a8b3326806a6d316185f8871363b39cc00a2f4e3
/* DWARF original prototype: void StrLoading(CServerXml * this) */

void __thiscall np_server_xml::CServerXml::StrLoading(CServerXml *this)

{
  undefined1 local_14 [7];
  allocator<char> local_d;
  
  std::allocator<char>::allocator();
                    /* try { // try from 0808f1a6 to 0808f1aa has its CatchHandler @ 0808f1e1 */
  std::string::string(local_14,"server_str.xml",(allocator *)&local_d);
                    /* try { // try from 0808f1b8 to 0808f1bc has its CatchHandler @ 0808f1bf */
  StrLoading(this,(string)local_14);
                    /* try { // try from 0808f1da to 0808f1de has its CatchHandler @ 0808f1e1 */
  std::string::~string(local_14);
  std::allocator<char>::~allocator(&local_d);
  return;
}

// Address: 0x808f20e
// Name: np_server_xml::CServerXml::StrLoading
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/ServerXml.cpp:44
// Evidence: ev_8a0f399fc3d3654fe23e31e88a1930706673e18f7f531231ed4f1241584b543a
/* DWARF original prototype: void StrLoading(CServerXml * this, string file) */

void __thiscall np_server_xml::CServerXml::StrLoading(CServerXml *this,string file)

{
  bool bVar1;
  TiXmlNode *pRootNode;
  
                    /* Unresolved local var: TiXmlNode * pRootNode@[???] */
  InitString(this);
  std::string::operator=(&this->xmlFileName_,(string *)file._M_dataplus._M_p);
  TiXmlNode::Clear((TiXmlNode *)&this->m_cStrDoc);
  bVar1 = TiXmlDocument::LoadFile(&this->m_cStrDoc,&this->xmlFileName_,TIXML_ENCODING_UNKNOWN);
  if (bVar1) {
    pRootNode = TiXmlNode::FirstChild((TiXmlNode *)&this->m_cStrDoc,"xml");
    if (pRootNode == (TiXmlNode *)0x0) {
      puts("[CServerXml] <xml> Tag Error");
    }
    else {
      CharsetInit(this,pRootNode);
      EventLoad(this,pRootNode);
      ProcessLoad(this,pRootNode);
      auctionStringLoad(this,pRootNode);
    }
  }
  else {
    printf("[CServerXml] Load Fail File : %s\n","server_str.xml");
  }
  return;
}

// Address: 0x808f2f6
// Name: np_server_xml::CServerXml::CharsetInit
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/ServerXml.cpp:79
// Evidence: ev_72d4badfac2a0065e40215e971fb4c71fb7144f4bf3e1e664847a7c2d2e21cb0
/* DWARF original prototype: void CharsetInit(CServerXml * this, TiXmlNode * pRootNode) */

void __thiscall np_server_xml::CServerXml::CharsetInit(CServerXml *this,TiXmlNode *pRootNode)

{
  TiXmlNode *pTVar1;
  TiXmlElement *this_00;
  char *__s1;
  int iVar2;
  
                    /* Unresolved local var: char * cTemp@[???]
                       Unresolved local var: TiXmlNode * pRoot@[???] */
  pTVar1 = TiXmlNode::FirstChild(pRootNode,"option");
  if (pTVar1 == (TiXmlNode *)0x0) {
    puts("[CServerXml] <option> Tag Error");
                    /* WARNING: Subroutine does not return */
    exit(-1);
  }
  pTVar1 = TiXmlNode::FirstChild(pTVar1,"charset");
  if (pTVar1 == (TiXmlNode *)0x0) {
    puts("[CServerXml] <charset> Tag Error");
                    /* WARNING: Subroutine does not return */
    exit(-1);
  }
  this_00 = (TiXmlElement *)(**(code **)(*(int *)pTVar1 + 0x2c))(pTVar1);
  __s1 = (char *)TiXmlElement::Attribute(this_00,"type");
  if (__s1 == (char *)0x0) {
    puts("[CServerXml] <type> Tag Error");
                    /* WARNING: Subroutine does not return */
    exit(-1);
  }
  iVar2 = strcmp(__s1,"kor");
  if (iVar2 == 0) {
    this->m_eCharSet = ENUM_CHARSET_KOR;
  }
  else {
    iVar2 = strcmp(__s1,"chn");
    if (iVar2 == 0) {
      this->m_eCharSet = ENUM_CHARSET_CHN;
    }
    else {
      iVar2 = strcmp(__s1,"jpn");
      if (iVar2 == 0) {
        this->m_eCharSet = ENUM_CHARSET_JPN;
      }
      else {
        iVar2 = strcmp(__s1,"usa");
        if (iVar2 == 0) {
          this->m_eCharSet = ENUM_CHARSET_USA;
        }
        else {
          iVar2 = strcmp(__s1,"twn");
          if (iVar2 != 0) {
            puts("[CServerXml] <type> Tag Error");
                    /* WARNING: Subroutine does not return */
            exit(-1);
          }
          this->m_eCharSet = ENUM_CHARSET_TWN;
        }
      }
    }
  }
  strcpy(this->m_cCharSet,__s1);
  return;
}

// Address: 0x808f496
// Name: np_server_xml::CServerXml::EventLoad
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/ServerXml.cpp:134
// Evidence: ev_e3ede12df383c4dad9f9ce0b4fc5d77c5c36a72466714ca0dc04a53774c710dd
/* DWARF original prototype: void EventLoad(CServerXml * this, TiXmlNode * pRootNode) */

void __thiscall np_server_xml::CServerXml::EventLoad(CServerXml *this,TiXmlNode *pRootNode)

{
  TiXmlElement *pTVar1;
  int local_20;
  TiXmlNode *local_1c;
  undefined4 local_18;
  char *local_14;
  TiXmlNode *local_10;
  
                    /* Unresolved local var: TiXmlNode * pRoot@[???] */
  local_1c = (TiXmlNode *)0x0;
  local_1c = TiXmlNode::FirstChild(pRootNode,"event_str");
  if (local_1c == (TiXmlNode *)0x0) {
    puts("[CServerXml] <event_str> Tag Skip!!");
  }
  else {
    local_1c = TiXmlNode::FirstChild(local_1c,"event");
    if (local_1c == (TiXmlNode *)0x0) {
      puts("[CServerXml] <event> Tag Error");
                    /* WARNING: Subroutine does not return */
      exit(-1);
    }
    for (; local_1c != (TiXmlNode *)0x0; local_1c = TiXmlNode::NextSibling(local_1c)) {
                    /* Unresolved local var: int un_ID@[???]
                       Unresolved local var: char * cSentence@[???]
                       Unresolved local var: char * strTemp@[???]
                       Unresolved local var: TiXmlNode * cNode@[???] */
      local_20 = 0;
      local_18 = 0;
      local_14 = (char *)0x0;
      local_10 = (TiXmlNode *)0x0;
      pTVar1 = (TiXmlElement *)(**(code **)(*(int *)local_1c + 0x2c))(local_1c);
      TiXmlElement::Attribute(pTVar1,"id",&local_20);
      RGBALoad(this,local_20,local_1c);
      local_10 = TiXmlNode::FirstChild(local_1c,this->m_cCharSet);
      if (local_10 == (TiXmlNode *)0x0) {
        printf("%s Tag Error\n",this);
                    /* WARNING: Subroutine does not return */
        exit(-1);
      }
      pTVar1 = (TiXmlElement *)(**(code **)(*(int *)local_10 + 0x2c))(local_10);
      local_14 = (char *)TiXmlElement::Attribute(pTVar1,"start_msg");
      StrPunish(this,local_20,local_14,ENUM_EVENT_STRING_START);
      pTVar1 = (TiXmlElement *)(**(code **)(*(int *)local_10 + 0x2c))(local_10);
      local_14 = (char *)TiXmlElement::Attribute(pTVar1,"end_msg");
      StrPunish(this,local_20,local_14,ENUM_EVENT_STRING_END);
    }
  }
  return;
}

// Address: 0x808f64c
// Name: np_server_xml::CServerXml::RGBALoad
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/ServerXml.cpp:189
// Evidence: ev_32356c8a3311fbcbe6ea8a17a1c365e3eaff741abd418b7ccb6754bd9ff6738a
/* DWARF original prototype: void RGBALoad(CServerXml * this, int eventID, TiXmlNode * pRootNode) */

void __thiscall
np_server_xml::CServerXml::RGBALoad(CServerXml *this,int eventID,TiXmlNode *pRootNode)

{
  TiXmlElement *pTVar1;
  char *pcVar2;
  int iVar3;
  undefined4 local_2c;
  undefined1 local_28 [16];
  pair<int,_int> local_18;
  TiXmlNode *local_10;
  
                    /* Unresolved local var: TiXmlNode * cNode@[???]
                       Unresolved local var: uniRGBA color@[???] */
  local_10 = (TiXmlNode *)0x0;
  local_10 = TiXmlNode::FirstChild(pRootNode,"color");
  if (local_10 == (TiXmlNode *)0x0) {
    printf("%s Tag Error\n",this);
                    /* WARNING: Subroutine does not return */
    exit(-1);
  }
  local_2c = 0;
  pTVar1 = (TiXmlElement *)(**(code **)(*(int *)local_10 + 0x2c))(local_10);
  pcVar2 = (char *)TiXmlElement::Attribute(pTVar1,"red");
  iVar3 = atoi(pcVar2);
  local_2c = CONCAT31(local_2c._1_3_,(char)iVar3);
  pTVar1 = (TiXmlElement *)(**(code **)(*(int *)local_10 + 0x2c))(local_10);
  pcVar2 = (char *)TiXmlElement::Attribute(pTVar1,"green");
  iVar3 = atoi(pcVar2);
  local_2c._0_2_ = CONCAT11((char)iVar3,(undefined1)local_2c);
  pTVar1 = (TiXmlElement *)(**(code **)(*(int *)local_10 + 0x2c))(local_10);
  pcVar2 = (char *)TiXmlElement::Attribute(pTVar1,"blue");
  iVar3 = atoi(pcVar2);
  local_2c._0_3_ = CONCAT12((char)iVar3,(undefined2)local_2c);
  pTVar1 = (TiXmlElement *)(**(code **)(*(int *)local_10 + 0x2c))(local_10);
  pcVar2 = (char *)TiXmlElement::Attribute(pTVar1,"alpha");
  iVar3 = atoi(pcVar2);
  local_2c = CONCAT13((char)iVar3,(undefined3)local_2c);
  std::pair<int,_int>::pair<int&,_int&>(&local_18,&eventID,&local_2c);
  std::pair<const_int,_int>::pair<int,_int>((pair<const_int,_int> *)(local_28 + 8),&local_18);
  std::map<int,_int,_std::less<int>,_std::allocator<std::pair<const_int,_int>_>_>::insert
            ((map<int,_int,_std::less<int>,_std::allocator<std::pair<const_int,_int>_>_> *)local_28,
             (pair<const_int,_int> *)&this->m_map_EventRGBA);
  return;
}

// Address: 0x808f79e
// Name: np_server_xml::CServerXml::ProcessLoad
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/ServerXml.cpp:212
// Evidence: ev_e1f18ea3f6c34258435ba68f4910fcad6684d92fa5180a657b07f1580ae9d549
/* DWARF original prototype: void ProcessLoad(CServerXml * this, TiXmlNode * pRootNode) */

void __thiscall np_server_xml::CServerXml::ProcessLoad(CServerXml *this,TiXmlNode *pRootNode)

{
  TiXmlElement *pTVar1;
  int local_20;
  TiXmlNode *local_1c;
  undefined4 local_18;
  char *local_14;
  TiXmlNode *local_10;
  
                    /* Unresolved local var: TiXmlNode * pRoot@[???] */
  local_1c = (TiXmlNode *)0x0;
  local_1c = TiXmlNode::FirstChild(pRootNode,"str");
  if (local_1c == (TiXmlNode *)0x0) {
    puts("[CServerXml] <str> Tag Skip!!");
  }
  else {
    local_1c = TiXmlNode::FirstChild(local_1c,"string");
    if (local_1c == (TiXmlNode *)0x0) {
      puts("[CServerXml] <string> Tag Error");
                    /* WARNING: Subroutine does not return */
      exit(-1);
    }
    for (; local_1c != (TiXmlNode *)0x0; local_1c = TiXmlNode::NextSibling(local_1c)) {
                    /* Unresolved local var: int un_ID@[???]
                       Unresolved local var: char * cSentence@[???]
                       Unresolved local var: char * strTemp@[???]
                       Unresolved local var: TiXmlNode * cNode@[???] */
      local_20 = 0;
      local_18 = 0;
      local_14 = (char *)0x0;
      local_10 = (TiXmlNode *)0x0;
      pTVar1 = (TiXmlElement *)(**(code **)(*(int *)local_1c + 0x2c))(local_1c);
      TiXmlElement::Attribute(pTVar1,"id",&local_20);
      local_10 = TiXmlNode::FirstChild(local_1c,this->m_cCharSet);
      if (local_10 == (TiXmlNode *)0x0) {
        printf("%s Tag Error\n",this);
        return;
      }
      pTVar1 = (TiXmlElement *)(**(code **)(*(int *)local_10 + 0x2c))(local_10);
      local_14 = (char *)TiXmlElement::Attribute(pTVar1,"text");
      StrPunish(this,local_20,local_14,ENUM_SERVER_STRING);
    }
  }
  return;
}

// Address: 0x808f8ea
// Name: np_server_xml::CServerXml::StrPunish
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/ServerXml.cpp:262
// Evidence: ev_ad642cae4448a931fe2e87a967b3ee6e0b803b14a3104ccbee93164f77260969
/* DWARF original prototype: void StrPunish(CServerXml * this, int nTextID, char * pText,
   _eStringType type) */

void __thiscall
np_server_xml::CServerXml::StrPunish(CServerXml *this,int nTextID,char *pText,_eStringType type)

{
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  *pmVar1;
  basic_string<char,_std::char_traits<char>,_std::allocator<char>_> local_5c;
  allocator<char> local_55;
  undefined1 local_54 [16];
  pair<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> local_44;
  undefined1 local_3c [16];
  pair<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> local_2c;
  undefined1 local_24 [16];
  pair<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> local_14;
  
                    /* Unresolved local var: string strText@[???] */
  if (pText != (char *)0x0) {
    std::allocator<char>::allocator();
                    /* try { // try from 0808f91b to 0808f91f has its CatchHandler @ 0808f922 */
    std::string::string(&local_5c,pText,(allocator *)&local_55);
    std::allocator<char>::~allocator(&local_55);
    if (type == ENUM_EVENT_STRING_START) {
      std::pair<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
      pair<int&,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>&>
                (&local_2c,&nTextID,&local_5c);
                    /* try { // try from 0808fa1f to 0808fa23 has its CatchHandler @ 0808fa65 */
      std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
      ::pair<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
                ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
                  *)(local_3c + 8),&local_2c);
      pmVar1 = &this->m_mapEventStartStr;
                    /* try { // try from 0808fa3b to 0808fa3f has its CatchHandler @ 0808fa50 */
      std::
      map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
      ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
                *)local_3c,
               (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
                *)pmVar1);
                    /* try { // try from 0808fa49 to 0808fa4d has its CatchHandler @ 0808fa65 */
      std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
      ::~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
               *)(local_3c + 8),(int)pmVar1);
                    /* try { // try from 0808fa83 to 0808faa5 has its CatchHandler @ 0808fb29 */
      std::pair<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::~pair
                (&local_2c,(int)pmVar1);
    }
    else if (type == ENUM_EVENT_STRING_END) {
      std::pair<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
      pair<int&,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>&>
                (&local_14,&nTextID,&local_5c);
                    /* try { // try from 0808fab3 to 0808fab7 has its CatchHandler @ 0808fafc */
      std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
      ::pair<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
                ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
                  *)(local_24 + 8),&local_14);
      pmVar1 = &this->m_mapEventEndStr;
                    /* try { // try from 0808fad2 to 0808fad6 has its CatchHandler @ 0808fae7 */
      std::
      map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
      ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
                *)local_24,
               (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
                *)pmVar1);
                    /* try { // try from 0808fae0 to 0808fae4 has its CatchHandler @ 0808fafc */
      std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
      ::~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
               *)(local_24 + 8),(int)pmVar1);
                    /* try { // try from 0808fb17 to 0808fb1b has its CatchHandler @ 0808fb29 */
      std::pair<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::~pair
                (&local_14,(int)pmVar1);
    }
    else if (type == ENUM_SERVER_STRING) {
                    /* try { // try from 0808f979 to 0808f97d has its CatchHandler @ 0808fb29 */
      std::pair<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
      pair<int&,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>&>
                (&local_44,&nTextID,&local_5c);
                    /* try { // try from 0808f98b to 0808f98f has its CatchHandler @ 0808f9d1 */
      std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
      ::pair<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
                ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
                  *)(local_54 + 8),&local_44);
      pmVar1 = &this->m_mapServerStr;
                    /* try { // try from 0808f9a7 to 0808f9ab has its CatchHandler @ 0808f9bc */
      std::
      map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
      ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
                *)local_54,
               (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
                *)pmVar1);
                    /* try { // try from 0808f9b5 to 0808f9b9 has its CatchHandler @ 0808f9d1 */
      std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
      ::~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
               *)(local_54 + 8),(int)pmVar1);
                    /* try { // try from 0808f9ef to 0808fa11 has its CatchHandler @ 0808fb29 */
      std::pair<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::~pair
                (&local_44,(int)pmVar1);
    }
    std::string::~string(&local_5c);
  }
  return;
}

// Address: 0x808fb50
// Name: np_server_xml::CServerXml::auctionStringLoad
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/ServerXml.cpp:289
// Evidence: ev_43cbc32e99a7e59b778150489ae416ad661e7d6a83f2ad3b64e351389af16b6d
/* DWARF original prototype: void auctionStringLoad(CServerXml * this, TiXmlNode * rootNode) */

void __thiscall np_server_xml::CServerXml::auctionStringLoad(CServerXml *this,TiXmlNode *rootNode)

{
  undefined1 uVar1;
  bool bVar2;
  TiXmlElement *pTVar3;
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  *__x;
  char *local_3c;
  int local_38;
  undefined1 local_34 [8];
  undefined1 local_2c [16];
  pair<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> local_1c;
  TiXmlNode *local_14;
  TiXmlNode *local_10;
  
                    /* Unresolved local var: TiXmlNode * xmlNode@[???] */
  local_14 = (TiXmlNode *)0x0;
  local_14 = TiXmlNode::FirstChild(rootNode,"auction");
  if (local_14 == (TiXmlNode *)0x0) {
    puts("[CServerXml] <auction> Tag Skip!!");
  }
  else {
    local_14 = TiXmlNode::FirstChild(local_14,"string");
    if (local_14 != (TiXmlNode *)0x0) {
      for (; local_14 != (TiXmlNode *)0x0; local_14 = TiXmlNode::NextSibling(local_14)) {
                    /* Unresolved local var: int textNo@[???]
                       Unresolved local var: char * stringTemp@[???]
                       Unresolved local var: TiXmlNode * localeNode@[???] */
        local_38 = 0;
        local_3c = (char *)0x0;
        local_10 = (TiXmlNode *)0x0;
        pTVar3 = (TiXmlElement *)(**(code **)(*(int *)local_14 + 0x2c))(local_14);
        TiXmlElement::Attribute(pTVar3,"id",&local_38);
        local_10 = TiXmlNode::FirstChild(local_14,this->m_cCharSet);
        if (local_10 == (TiXmlNode *)0x0) {
          printf("%s Tag Error\n",this);
          return;
        }
        pTVar3 = (TiXmlElement *)(**(code **)(*(int *)local_10 + 0x2c))(local_10);
        local_3c = (char *)TiXmlElement::Attribute(pTVar3,"text");
        std::
        map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
        ::end((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
               *)local_34);
        std::
        map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
        ::find((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
                *)(local_34 + 4),(int *)&this->auctionString_);
        bVar2 = std::
                _Rb_tree_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
                ::operator!=((_Rb_tree_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
                              *)(local_34 + 4),
                             (_Rb_tree_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
                              *)local_34);
        if (bVar2) {
          printf("%s Tag Invalid text id : %d\n",this,local_38);
                    /* WARNING: Subroutine does not return */
          exit(-1);
        }
        std::pair<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
        pair<int&,_const_char*&>(&local_1c,&local_38,&local_3c);
                    /* try { // try from 0808fce6 to 0808fcea has its CatchHandler @ 0808fd38 */
        std::
        pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
        pair<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
                  ((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
                    *)(local_2c + 8),&local_1c);
        __x = &this->auctionString_;
                    /* try { // try from 0808fd05 to 0808fd09 has its CatchHandler @ 0808fd23 */
        std::
        map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
        ::insert((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
                  *)local_2c,
                 (pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
                  *)__x);
        uVar1 = local_2c[4];
                    /* try { // try from 0808fd1c to 0808fd20 has its CatchHandler @ 0808fd38 */
        std::
        pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
        ~pair((pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>
               *)(local_2c + 8),(int)__x);
        std::pair<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>::
        ~pair(&local_1c,(int)__x);
        if (uVar1 != _S_black) {
          printf("%s Tag Invalid text : %d, %s\n",this,local_38,local_3c);
                    /* WARNING: Subroutine does not return */
          exit(-1);
        }
      }
    }
  }
  return;
}

// Address: 0x808fdb6
// Name: np_server_xml::CServerXml::GetServerString
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/ServerXml.cpp:335
// Evidence: ev_c646d70c84f4e3b703d0db903ca936b1ec4e1d2cb32377f944b76538bcad5643
/* DWARF original prototype: string GetServerString(CServerXml * this, int nTextID, bool * pbResult)
    */

string __thiscall
np_server_xml::CServerXml::GetServerString(CServerXml *this,int nTextID,bool *pbResult)

{
  bool bVar1;
  pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *ppVar2;
  undefined1 *in_stack_00000010;
  _Const_Base_ptr local_20;
  _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  local_1c;
  string local_18;
  allocator<char> local_11;
  _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  local_10;
  
                    /* Unresolved local var: string ret@[???]
                       Unresolved local var:
                       _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
                       pIter@[???] */
  std::allocator<char>::allocator();
                    /* try { // try from 0808fde1 to 0808fde5 has its CatchHandler @ 0808fde8 */
  std::string::string(&local_18,"",(allocator *)&local_11);
  std::allocator<char>::~allocator(&local_11);
  std::
  _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  ::_Rb_tree_const_iterator(&local_1c);
                    /* try { // try from 0808fe30 to 0808feb4 has its CatchHandler @ 0808feb7 */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::find((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
          *)&local_20,(int *)(nTextID + 0x58));
  local_1c._M_node = local_20;
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::end((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
         *)&local_10);
  bVar1 = std::
          _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
          ::operator!=(&local_1c,&local_10);
  if (bVar1) {
    if (in_stack_00000010 != (undefined1 *)0x0) {
      *in_stack_00000010 = 1;
    }
    ppVar2 = std::
             _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
             ::operator->(&local_1c);
    std::string::string(this,&ppVar2->second);
  }
  else {
    if (in_stack_00000010 != (undefined1 *)0x0) {
      *in_stack_00000010 = 0;
    }
    std::string::string(this,&local_18);
  }
  std::string::~string(&local_18);
  return (string)(_Alloc_hider)this;
}

// Address: 0x808feee
// Name: np_server_xml::CServerXml::GetEventRGBA
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/ServerXml.cpp:357
// Evidence: ev_07268c18cb9a14543446c247e9295c571a531e65dc9301196e643d93cbaa6530
/* DWARF original prototype: int GetEventRGBA(CServerXml * this, int nEventID) */

int __thiscall np_server_xml::CServerXml::GetEventRGBA(CServerXml *this,int nEventID)

{
  bool bVar1;
  pair<const_int,_int> *ppVar2;
  int iVar3;
  _Const_Base_ptr local_20 [3];
  _Rb_tree_const_iterator<std::pair<const_int,_int>_> local_14;
  _Rb_tree_const_iterator<std::pair<const_int,_int>_> local_10 [3];
  
                    /* Unresolved local var: _Rb_tree_const_iterator<std::pair<const_int,_int>_>
                       pIter@[???] */
  std::_Rb_tree_const_iterator<std::pair<const_int,_int>_>::_Rb_tree_const_iterator(&local_14);
  std::map<int,_int,_std::less<int>,_std::allocator<std::pair<const_int,_int>_>_>::find
            ((map<int,_int,_std::less<int>,_std::allocator<std::pair<const_int,_int>_>_> *)local_20,
             (int *)&this->m_map_EventRGBA);
  local_14._M_node = local_20[0];
  std::map<int,_int,_std::less<int>,_std::allocator<std::pair<const_int,_int>_>_>::end
            ((map<int,_int,_std::less<int>,_std::allocator<std::pair<const_int,_int>_>_> *)local_10)
  ;
  bVar1 = std::_Rb_tree_const_iterator<std::pair<const_int,_int>_>::operator!=(&local_14,local_10);
  if (bVar1) {
    ppVar2 = std::_Rb_tree_const_iterator<std::pair<const_int,_int>_>::operator->(&local_14);
    iVar3 = ppVar2->second;
  }
  else {
    iVar3 = 0;
  }
  return iVar3;
}

// Address: 0x808ff70
// Name: np_server_xml::CServerXml::getAuctionString
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/ServerXml.cpp:372
// Evidence: ev_465312b6064facbedddf760614c654c3091da96e59ff23d3ebedc63ec2dd00da
/* DWARF original prototype: string getAuctionString(CServerXml * this, int textNo, bool * result)
    */

string __thiscall
np_server_xml::CServerXml::getAuctionString(CServerXml *this,int textNo,bool *result)

{
  bool bVar1;
  pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *ppVar2;
  undefined1 *in_stack_00000010;
  _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  local_20;
  _Rb_tree_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  local_1c;
  _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  local_18;
  _Rb_tree_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  local_14;
  allocator<char> local_d;
  
                    /* Unresolved local var:
                       _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
                       findResult@[???] */
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::find((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
          *)&local_1c,(int *)(textNo + 0xb8));
  std::
  _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  ::_Rb_tree_const_iterator(&local_20,&local_1c);
  std::
  map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
  ::end((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
         *)&local_14);
  std::
  _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  ::_Rb_tree_const_iterator(&local_18,&local_14);
  bVar1 = std::
          _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
          ::operator!=(&local_20,&local_18);
  if (bVar1) {
    *in_stack_00000010 = 1;
    ppVar2 = std::
             _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
             ::operator->(&local_20);
    std::string::string(this,&ppVar2->second);
  }
  else {
    *in_stack_00000010 = 0;
    std::allocator<char>::allocator();
                    /* try { // try from 0809003b to 0809003f has its CatchHandler @ 08090042 */
    std::string::string(this,"",(allocator *)&local_d);
    std::allocator<char>::~allocator(&local_d);
  }
  return (string)(_Alloc_hider)this;
}

// Address: 0x8090078
// Name: np_server_xml::CServerXml::GetEventString
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/ServerXml.cpp:386
// Evidence: ev_cf9cdb11e86ab4df88aac58ef381d3ec58a8a0b691e3759302da58a54633cd59
/* DWARF original prototype: string GetEventString(CServerXml * this, int nTextID, _eStringType
   type, bool * pbResult) */

string __thiscall
np_server_xml::CServerXml::GetEventString
          (CServerXml *this,int nTextID,_eStringType type,bool *pbResult)

{
  bool bVar1;
  pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_> *ppVar2;
  undefined1 *in_stack_00000014;
  _Const_Base_ptr local_30 [4];
  _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  local_20;
  string local_1c;
  allocator<char> local_15;
  _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  local_14;
  _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  local_10;
  
                    /* Unresolved local var: string ret@[???]
                       Unresolved local var:
                       _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
                       pIter@[???] */
  std::allocator<char>::allocator();
                    /* try { // try from 080900a3 to 080900a7 has its CatchHandler @ 080900aa */
  std::string::string(&local_1c,"",(allocator *)&local_15);
  std::allocator<char>::~allocator(&local_15);
  std::
  _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
  ::_Rb_tree_const_iterator(&local_20);
  if (pbResult == (bool *)0x1) {
                    /* try { // try from 08090108 to 08090249 has its CatchHandler @ 0809024c */
    std::
    map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
    ::find((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_30,(int *)(nTextID + 0x70));
    local_20._M_node = local_30[0];
    std::
    map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
    ::end((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
           *)&local_14);
    bVar1 = std::
            _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
            ::operator!=(&local_20,&local_14);
    if (bVar1) {
      if (in_stack_00000014 != (undefined1 *)0x0) {
        *in_stack_00000014 = 1;
      }
      ppVar2 = std::
               _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
               ::operator->(&local_20);
      std::string::string(this,&ppVar2->second);
    }
    else {
      if (in_stack_00000014 != (undefined1 *)0x0) {
        *in_stack_00000014 = 0;
      }
      std::string::string(this,&local_1c);
    }
  }
  else if (pbResult == (bool *)0x2) {
    std::
    map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
    ::find((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
            *)local_30,(int *)(nTextID + 0x88));
    local_20._M_node = local_30[0];
    std::
    map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
    ::end((map<int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>,_std::less<int>,_std::allocator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>_>
           *)&local_10);
    bVar1 = std::
            _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
            ::operator!=(&local_20,&local_10);
    if (bVar1) {
      if (in_stack_00000014 != (undefined1 *)0x0) {
        *in_stack_00000014 = 1;
      }
      ppVar2 = std::
               _Rb_tree_const_iterator<std::pair<const_int,_std::basic_string<char,_std::char_traits<char>,_std::allocator<char>_>_>_>
               ::operator->(&local_20);
      std::string::string(this,&ppVar2->second);
    }
    else {
      if (in_stack_00000014 != (undefined1 *)0x0) {
        *in_stack_00000014 = 0;
      }
      std::string::string(this,&local_1c);
    }
  }
  else {
    std::string::string(this,&local_1c);
  }
  std::string::~string(&local_1c);
  return (string)(_Alloc_hider)this;
}

// Address: 0x8090282
// Name: __static_initialization_and_destruction_0
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/ServerXml.cpp:434
// Evidence: ev_4483f2b06d2fce73ba1363aca914e43d6d3fc250b7265f903f43f73eea1cc108
void __static_initialization_and_destruction_0(int __initialize_p,int __priority)

{
  if ((__initialize_p == 1) && (__priority == 0xffff)) {
    std::ios_base::Init::Init(&std::__ioinit);
    __cxa_atexit(std::ios_base::Init::~Init,&std::__ioinit,&__dso_handle);
    np_server_xml::CServerXml::CServerXml(&g_ServerString_);
    __cxa_atexit(np_server_xml::CServerXml::~CServerXml,&g_ServerString_,&__dso_handle);
  }
  return;
}

// Address: 0x80902eb
// Name: _GLOBAL__I_g_ServerString_
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/../../../../ServerCommon/ServerXml.cpp:434
// Evidence: ev_a33cba3343485a06b1aa5265cbf6940919042a76b6d02d3c6ea8775125b566bc
/* WARNING: Unknown calling convention -- yet parameter storage is locked */

void _GLOBAL__I_g_ServerString_(void)

{
  __static_initialization_and_destruction_0(1,0xffff);
  return;
}

