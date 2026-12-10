/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.entity;

public final class Pair<A, B> {
    private final A mFirst;
    private final B mSecond;

    private Pair(A first, B second) {
        this.mFirst = first;
        this.mSecond = second;
    }

    public static <A, B> Pair<A, B> create(A first, B second) {
        return new Pair<A, B>(first, second);
    }

    public A getFirst() {
        return this.mFirst;
    }

    public B getSecond() {
        return this.mSecond;
    }

    public int hashCode() {
        int prime = 31;
        int result = 1;
        result = 31 * result + (this.mFirst == null ? 0 : this.mFirst.hashCode());
        result = 31 * result + (this.mSecond == null ? 0 : this.mSecond.hashCode());
        return result;
    }

    public boolean equals(Object obj) {
        if (this == obj) {
            return true;
        }
        if (obj == null || this.getClass() != obj.getClass() || !(obj instanceof Pair)) {
            return false;
        }
        Pair other = (Pair)obj;
        return this.compare(this.mFirst, other.mFirst) && this.compare(this.mSecond, other.mSecond);
    }

    private <C> boolean compare(C value1, C value2) {
        if (value1 == null) {
            return value2 == null;
        }
        return value1.equals(value2);
    }
}

