/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.entity;

import com.ohos.entity.Parameters;
import com.ohos.hapsigntool.entity.Options;
import com.ohos.hapsigntool.error.ParamException;

public class VerifyProfileParameters
implements Parameters {
    private String inFile;
    private String outFile;

    @Override
    public Options toOptions() throws ParamException {
        Options options = new Options();
        if (this.inFile == null) {
            throw new ParamException("inFile");
        }
        options.put("inFile", this.inFile);
        if (this.outFile != null) {
            options.put("outFile", this.outFile);
        }
        return options;
    }

    public String getInFile() {
        return this.inFile;
    }

    public void setInFile(String inFile) {
        this.inFile = inFile;
    }

    public String getOutFile() {
        return this.outFile;
    }

    public void setOutFile(String outFile) {
        this.outFile = outFile;
    }
}

