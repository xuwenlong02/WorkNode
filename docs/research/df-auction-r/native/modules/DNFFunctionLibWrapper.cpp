/* REA / Ghidra decompiler pseudocode; not original source and not directly compilable.
 * Target SHA-256: b31eafd5068b450929133365f071fc2d0dedc7a8a5b80f9c81da44ce4008290c
 * Each function cites its retained REA Evidence ID.
 */

// Address: 0x806bd14
// Name: DNFFLibWrapper::Char2Hex
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/DNFFunctionLibWrapper.cpp:7
// Evidence: ev_2fbed2ed62bfab837cea9f4e18902ead89247e4e9717e9cc4874ed7158ce5521
void DNFFLibWrapper::Char2Hex(uchar ch,char *szHex)

{
  *szHex = Char2Hex::lexical_block_0::saucHex[(int)(uint)ch >> 4];
  szHex[1] = Char2Hex::lexical_block_0::saucHex[ch & 0xf];
  szHex[2] = '\0';
  return;
}

// Address: 0x806bd56
// Name: DNFFLibWrapper::Hex2Char
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/DNFFunctionLibWrapper.cpp:16
// Evidence: ev_048ff61b4ec18bd5686c9acd0d2b1bc217706813e7b96721f37b8edbe8f6e110
bool DNFFLibWrapper::Hex2Char(char *szHex,uchar *rch)

{
  char *pcVar1;
  
  if ((*szHex < '0') || ('9' < *szHex)) {
    if ((*szHex < 'a') || ('f' < *szHex)) {
      return false;
    }
    *rch = *szHex + 0xa9;
  }
  else {
    *rch = *szHex + 0xd0;
  }
  pcVar1 = szHex + 1;
  if ((*pcVar1 < '0') || ('9' < *pcVar1)) {
    if ((*pcVar1 < 'a') || ('f' < *pcVar1)) {
      return false;
    }
    *rch = *rch << 4;
    *rch = *rch + *pcVar1 + 0xa9;
  }
  else {
    *rch = *rch << 4;
    *rch = *rch + *pcVar1 + 0xd0;
  }
  return true;
}

// Address: 0x806be37
// Name: DNFFLibWrapper::Binary2Hex
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/DNFFunctionLibWrapper.cpp:37
// Evidence: ev_bb40f2676f73e66ecbca59a9b00f1a543e5b3ff4099a8ccf303d3e825a9e81dc
void DNFFLibWrapper::Binary2Hex(uchar *pucBinStr,int iBinSize,char *pszHexStr)

{
  char local_17 [3];
  int local_14;
  uchar *local_10;
  
                    /* Unresolved local var: int i@[???]
                       Unresolved local var: char[3] szHex@[???]
                       Unresolved local var: uchar * pucBinStr1@[???] */
  local_10 = pucBinStr;
  *pszHexStr = '\0';
  for (local_14 = 0; local_14 < iBinSize; local_14 = local_14 + 1) {
    Char2Hex(*local_10,local_17);
    strcat(pszHexStr,local_17);
    local_10 = local_10 + 1;
  }
  return;
}

// Address: 0x806be93
// Name: DNFFLibWrapper::Hex2Binary
// DWARF: /home/neople/source/DNFServer/GameServer/ServerLab/Auction/AuctionServer/GameData/DNFFunctionLibWrapper.cpp:51
// Evidence: ev_234dbd0f8e423d645ffb2dd61891b7deeb3d89005ed8dabedfbaf3a154179317
bool DNFFLibWrapper::Hex2Binary(char *pszHexStr,uchar *pucBinStr,int iBinSize)

{
  bool bVar1;
  uchar local_9;
  int local_8;
  
                    /* Unresolved local var: int i@[???]
                       Unresolved local var: uchar ch@[???] */
  local_8 = 0;
  while( true ) {
    if (iBinSize <= local_8) {
      return true;
    }
    bVar1 = Hex2Char(pszHexStr,&local_9);
    if (!bVar1) break;
    *pucBinStr = local_9;
    local_8 = local_8 + 1;
    pszHexStr = pszHexStr + 2;
    pucBinStr = pucBinStr + 1;
  }
  return false;
}

