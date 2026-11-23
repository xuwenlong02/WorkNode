/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.codegenie.common.exception.AIRuntimeException
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.editor.Document
 *  com.intellij.openapi.fileEditor.FileDocumentManager
 *  com.intellij.openapi.fileEditor.FileEditorManager
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.vfs.LocalFileSystem
 *  com.intellij.openapi.vfs.VirtualFile
 *  lombok.Generated
 *  org.eclipse.jgit.api.Git
 *  org.eclipse.jgit.api.ResetCommand$ResetType
 *  org.eclipse.jgit.api.errors.GitAPIException
 *  org.eclipse.jgit.lib.Repository
 *  org.eclipse.jgit.revwalk.RevCommit
 *  org.eclipse.jgit.storage.file.FileRepositoryBuilder
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.context;

import com.huawei.codegenie.common.exception.AIRuntimeException;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.editor.Document;
import com.intellij.openapi.fileEditor.FileDocumentManager;
import com.intellij.openapi.fileEditor.FileEditorManager;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.vfs.LocalFileSystem;
import com.intellij.openapi.vfs.VirtualFile;
import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.OpenOption;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.Map;
import java.util.Objects;
import java.util.concurrent.ConcurrentHashMap;
import lombok.Generated;
import org.eclipse.jgit.api.Git;
import org.eclipse.jgit.api.ResetCommand;
import org.eclipse.jgit.api.errors.GitAPIException;
import org.eclipse.jgit.lib.Repository;
import org.eclipse.jgit.revwalk.RevCommit;
import org.eclipse.jgit.storage.file.FileRepositoryBuilder;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class GitSnapshotManager {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(GitSnapshotManager.class);
    private static final String GIT_PATH = ".codegenie/.git";
    private final File projectDir;
    private Git git;
    private final Project project;
    private final Map<String, String> messageIdGitHashMap = new ConcurrentHashMap<String, String>();

    public GitSnapshotManager(Project project) {
        this.project = project;
        this.projectDir = new File(Objects.requireNonNull(project.getBasePath()));
        this.init();
    }

    public void init() {
        if (this.git != null) {
            return;
        }
        try {
            File gitDir = new File(this.projectDir, GIT_PATH);
            if (gitDir.exists()) {
                FileRepositoryBuilder builder = new FileRepositoryBuilder();
                Repository repository = ((FileRepositoryBuilder)((FileRepositoryBuilder)((FileRepositoryBuilder)builder.setGitDir(gitDir)).readEnvironment()).findGitDir()).build();
                this.git = new Git(repository);
            } else {
                Path gitIgnore;
                boolean existsGitFile = new File(this.projectDir, ".git").exists();
                this.git = Git.init().setDirectory(this.projectDir).setGitDir(gitDir).call();
                File gitFile = new File(this.projectDir, ".git");
                if (gitFile.exists() && !existsGitFile) {
                    gitFile.delete();
                }
                if (!(gitIgnore = Paths.get(this.projectDir.getCanonicalPath(), ".gitignore")).toFile().exists()) {
                    Files.writeString(gitIgnore, (CharSequence)".git/\n*.class\n", new OpenOption[0]);
                    this.git.add().addFilepattern(".gitignore").call();
                    this.git.commit().setMessage("Initial: add .gitignore").call();
                }
                this.snapshot("init");
            }
            Iterable commits = this.git.log().call();
            for (RevCommit commit : commits) {
                String commitId = commit.getName();
                String commitMessage = commit.getShortMessage();
                this.messageIdGitHashMap.put(commitMessage, commitId);
            }
        }
        catch (IOException | GitAPIException e) {
            throw new AIRuntimeException("Failed to init git");
        }
    }

    public void snapshot(String messageId) {
        try {
            this.git.add().addFilepattern(".").call();
            RevCommit commit = this.git.commit().setMessage(messageId).call();
            this.messageIdGitHashMap.put(messageId, commit.getName());
        }
        catch (GitAPIException e) {
            throw new AIRuntimeException("Failed to commit changes");
        }
    }

    public void reset(String messageId) throws GitAPIException {
        String commitId = this.messageIdGitHashMap.get(messageId);
        if (commitId == null) {
            log.warn("Message ID not found to reset: {}", (Object)messageId);
            return;
        }
        ApplicationManager.getApplication().invokeLater(() -> {
            FileEditorManager editorManager = FileEditorManager.getInstance((Project)this.project);
            VirtualFile virtualFile = editorManager.getSelectedEditor().getFile();
            if (virtualFile == null) {
                return;
            }
            Document document = FileDocumentManager.getInstance().getDocument(virtualFile);
            if (document != null) {
                FileDocumentManager.getInstance().saveDocument(document);
            }
        });
        this.git.clean().setCleanDirectories(true).call();
        this.git.reset().setMode(ResetCommand.ResetType.HARD).setRef(commitId).call();
        log.info("Successfully reset message: {}", (Object)messageId);
        this.close();
        LocalFileSystem.getInstance().refresh(false);
    }

    public void close() {
        if (this.git != null) {
            this.git.close();
        }
    }

    @Generated
    public File getProjectDir() {
        return this.projectDir;
    }

    @Generated
    public Git getGit() {
        return this.git;
    }

    @Generated
    public Project getProject() {
        return this.project;
    }

    @Generated
    public Map<String, String> getMessageIdGitHashMap() {
        return this.messageIdGitHashMap;
    }

    @Generated
    public void setGit(Git git) {
        this.git = git;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof GitSnapshotManager)) {
            return false;
        }
        GitSnapshotManager other = (GitSnapshotManager)o;
        if (!other.canEqual(this)) {
            return false;
        }
        File this$projectDir = this.getProjectDir();
        File other$projectDir = other.getProjectDir();
        if (this$projectDir == null ? other$projectDir != null : !((Object)this$projectDir).equals(other$projectDir)) {
            return false;
        }
        Git this$git = this.getGit();
        Git other$git = other.getGit();
        if (this$git == null ? other$git != null : !this$git.equals(other$git)) {
            return false;
        }
        Project this$project = this.getProject();
        Project other$project = other.getProject();
        if (this$project == null ? other$project != null : !this$project.equals(other$project)) {
            return false;
        }
        Map<String, String> this$messageIdGitHashMap = this.getMessageIdGitHashMap();
        Map<String, String> other$messageIdGitHashMap = other.getMessageIdGitHashMap();
        return !(this$messageIdGitHashMap == null ? other$messageIdGitHashMap != null : !((Object)this$messageIdGitHashMap).equals(other$messageIdGitHashMap));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof GitSnapshotManager;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        File $projectDir = this.getProjectDir();
        result = result * 59 + ($projectDir == null ? 43 : ((Object)$projectDir).hashCode());
        Git $git = this.getGit();
        result = result * 59 + ($git == null ? 43 : $git.hashCode());
        Project $project = this.getProject();
        result = result * 59 + ($project == null ? 43 : $project.hashCode());
        Map<String, String> $messageIdGitHashMap = this.getMessageIdGitHashMap();
        result = result * 59 + ($messageIdGitHashMap == null ? 43 : ((Object)$messageIdGitHashMap).hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "GitSnapshotManager(projectDir=" + String.valueOf(this.getProjectDir()) + ", git=" + String.valueOf(this.getGit()) + ", project=" + String.valueOf(this.getProject()) + ", messageIdGitHashMap=" + String.valueOf(this.getMessageIdGitHashMap()) + ")";
    }
}

