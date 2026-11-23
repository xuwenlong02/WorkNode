/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.codesigning.fsverity;

import com.ohos.hapsigntool.codesigning.fsverity.FsVerityHashAlgorithm;

public class MerkleTree {
    public final byte[] rootHash;
    public final byte[] tree;
    public final FsVerityHashAlgorithm fsVerityHashAlgorithm;

    MerkleTree(byte[] rootHash, byte[] tree, FsVerityHashAlgorithm fsVerityHashAlgorithm) {
        this.rootHash = rootHash;
        this.tree = tree;
        this.fsVerityHashAlgorithm = fsVerityHashAlgorithm;
    }
}

