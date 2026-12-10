/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.execution.ExecutionException
 *  com.intellij.execution.configurations.GeneralCommandLine
 *  com.intellij.execution.process.CapturingProcessHandler
 *  com.intellij.execution.process.ProcessOutput
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.util.SystemInfo
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.util.execution.ParametersListUtil
 */
package com.huawei.deveco.hdclib.ohos.hdc;

import com.huawei.deveco.hdclib.ohos.hdc.HdcConstants;
import com.intellij.execution.ExecutionException;
import com.intellij.execution.configurations.GeneralCommandLine;
import com.intellij.execution.process.CapturingProcessHandler;
import com.intellij.execution.process.ProcessOutput;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.util.SystemInfo;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.util.execution.ParametersListUtil;
import java.io.BufferedReader;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class HdcCommand {
    private static final Logger LOG = Logger.getInstance(HdcCommand.class);
    private static final String VERSION = "-v";
    private static final String TAG = "HdcCommand";
    private static final String SPACE = " ";
    private static final int CHECK_SERVER_LENGTH = 2;
    private static final int CLIENT_INDEX = 0;
    private static final int SERVER_INDEX = 1;
    private String mHdcPath;
    private Process mProcess;
    private int status = -1;
    private ExecutorService mCachedThreadPool = Executors.newCachedThreadPool();

    protected HdcCommand(String path) {
        this.mHdcPath = path;
    }

    public boolean executeHdcCommand(String command) {
        if (command != null) {
            return this.processCommand(command);
        }
        return false;
    }

    protected boolean isCorrectVersion(String hdcLocation) {
        String result = null;
        if (this.mHdcPath.equals(hdcLocation)) {
            result = this.processCmdCommand(VERSION);
        }
        return result != null && !"".equals(result);
    }

    protected boolean killOldServerIfNeeded() {
        String result = this.processCmdCommand("checkserver");
        LOG.info(String.format("checkserver result is: %s", result));
        if (result == null) {
            return false;
        }
        String[] versions = result.split(",");
        if (versions.length != 2) {
            LOG.info(String.format("checkserver result length is: %s", versions.length));
            return false;
        }
        String clientVersion = versions[0].trim();
        String serverVersion = versions[1].trim();
        if (clientVersion.contains(SPACE) && serverVersion.contains(SPACE)) {
            clientVersion = clientVersion.substring(clientVersion.indexOf(SPACE));
            serverVersion = serverVersion.substring(serverVersion.indexOf(SPACE));
            LOG.info(String.format("client version is: %s, server version is: %s", clientVersion, serverVersion));
            if (!clientVersion.equalsIgnoreCase(serverVersion)) {
                this.processCmdCommand("kill");
                return true;
            }
        }
        return false;
    }

    private boolean processCommand(String str) {
        String result = this.processCmdCommand(str);
        String command = this.mHdcPath + SPACE + str;
        if ("Unknown operation command...".equals(result)) {
            LOG.info(String.format(Locale.ENGLISH, "exec %s failed. %s", command, "Unknown operation command..."));
            return false;
        }
        if (this.status != 0) {
            LOG.info("exec hdc command failed -- run manually if necessary");
            return false;
        }
        LOG.info("exec hdc command succeeded");
        return true;
    }

    public String processCmdCommand(String value) {
        File file = new File(this.mHdcPath);
        if (StringUtil.isEmpty((String)this.mHdcPath) || !file.exists()) {
            LOG.info("hdc_std path no exists");
            return "hdc_std path no exists";
        }
        String parent = file.getParent();
        String[] commands = this.getCommands(value);
        ProcessBuilder processBuilder = new ProcessBuilder(commands);
        File dir = new File(parent);
        processBuilder.directory(dir);
        StringBuilder errStr = new StringBuilder();
        StringBuilder stdStr = new StringBuilder();
        try {
            this.mProcess = processBuilder.start();
            this.status = this.getProcessOutput(this.mProcess, errStr, stdStr);
        }
        catch (IOException | InterruptedException error) {
            LOG.info(String.format("processBuilder error %s", error.getMessage()));
        }
        if (StringUtil.isNotEmpty((String)errStr.toString())) {
            LOG.info(String.format("execute command %s error %s", value, errStr));
        }
        return stdStr.toString();
    }

    public String executeHdcCommand(String command, int timeoutInMilliseconds, boolean destroyOnTimeout) throws ExecutionException {
        File file = new File(this.mHdcPath);
        if (StringUtil.isEmpty((String)this.mHdcPath) || !file.exists()) {
            String errorMsg = "The hdc executable file does not exist.";
            LOG.warn(errorMsg);
            return errorMsg;
        }
        String parent = file.getParent();
        ArrayList<String> commands = new ArrayList<String>();
        String hdcBinary = SystemInfo.isWindows ? "hdc.exe" : "./hdc";
        commands.add(hdcBinary);
        commands.addAll(ParametersListUtil.parse((String)command, (boolean)false, (boolean)true));
        GeneralCommandLine generalCommandLine = new GeneralCommandLine(commands);
        generalCommandLine.setWorkDirectory(parent);
        generalCommandLine.setExePath(this.mHdcPath);
        generalCommandLine.setRedirectErrorStream(true);
        CapturingProcessHandler capturingProcessHandler = new CapturingProcessHandler(generalCommandLine);
        ProcessOutput processOutput = capturingProcessHandler.runProcess(timeoutInMilliseconds, destroyOnTimeout);
        String stdout = processOutput.getStdout();
        if (StringUtil.isEmpty((String)stdout)) {
            String errorMsg = "The execution result of the hdc command is empty.";
            LOG.warn(errorMsg);
            return errorMsg;
        }
        if (processOutput.getExitCode() == 0 && !processOutput.isTimeout()) {
            return stdout;
        }
        String stderr = processOutput.getStderr();
        if (StringUtil.isEmpty((String)stderr)) {
            String errorMsg = "The hdc command execution error resulted in an empty output.";
            LOG.warn(errorMsg);
            return processOutput.getStdout();
        }
        String errorMsg = processOutput.isTimeout() ? "hdc command time out" : "hdc command execute exit code is " + processOutput.getExitCode();
        LOG.warn(errorMsg);
        return stderr;
    }

    private String[] getCommands(String value) {
        String[] commands;
        String executableName = null;
        if (this.mHdcPath.contains(HdcConstants.FN_HDC_STD)) {
            executableName = HdcConstants.FN_HDC_STD;
        } else if (this.mHdcPath.contains(HdcConstants.FN_HDC)) {
            executableName = HdcConstants.FN_HDC;
        } else {
            LOG.info("Invalid HDC path.");
        }
        if (SystemInfo.isWindows) {
            String command = String.format(Locale.ENGLISH, ".\\%s %s", executableName, value);
            commands = new String[]{"cmd.exe", "/c", command};
        } else {
            String command = String.format(Locale.ENGLISH, "./%s -c %s", executableName, value);
            commands = new String[]{"bash", "-c", command};
        }
        return commands;
    }

    private int getProcessOutput(final Process process, final StringBuilder error, final StringBuilder std) throws InterruptedException {
        this.mCachedThreadPool.execute(new Runnable(){

            @Override
            public void run() {
                HdcCommand.this.getInputStreamOutput(process.getErrorStream(), error);
            }
        });
        this.mCachedThreadPool.execute(new Runnable(){

            @Override
            public void run() {
                HdcCommand.this.getInputStreamOutput(process.getInputStream(), std);
            }
        });
        return process.waitFor();
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private void getInputStreamOutput(InputStream inputStream, StringBuilder stringBuilder) {
        InputStreamReader is = new InputStreamReader(inputStream, StandardCharsets.UTF_8);
        BufferedReader errReader = new BufferedReader(is);
        try {
            String line;
            while ((line = errReader.readLine()) != null) {
                stringBuilder.append(line);
            }
        }
        catch (IOException error) {
            LOG.info(String.format("HdcCommand getInputStreamOutput %s", error.getMessage()));
        }
        finally {
            this.close(is, errReader);
        }
    }

    private void close(InputStreamReader input, BufferedReader buff) {
        try {
            if (input != null) {
                input.close();
            }
        }
        catch (IOException err) {
            LOG.info(String.format("HdcCommand close InputStreamReader resource %s", err.getMessage()));
        }
        try {
            if (buff != null) {
                buff.close();
            }
        }
        catch (IOException ioException) {
            LOG.info(String.format("HdcCommand close BufferedReader resource %s", ioException.getMessage()));
        }
    }

    public String getHdcLibVersion() {
        return this.processCmdCommand(VERSION);
    }
}

