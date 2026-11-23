/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.google.protobuf.AbstractMessage
 *  com.google.protobuf.AbstractMessage$Builder
 *  com.google.protobuf.AbstractMessageLite
 *  com.google.protobuf.AbstractMessageLite$Builder
 *  com.google.protobuf.AbstractMessageLite$InternalOneOfEnum
 *  com.google.protobuf.ByteString
 *  com.google.protobuf.CodedInputStream
 *  com.google.protobuf.CodedOutputStream
 *  com.google.protobuf.Descriptors$Descriptor
 *  com.google.protobuf.Descriptors$FieldDescriptor
 *  com.google.protobuf.Descriptors$FileDescriptor
 *  com.google.protobuf.Descriptors$OneofDescriptor
 *  com.google.protobuf.ExtensionRegistry
 *  com.google.protobuf.ExtensionRegistryLite
 *  com.google.protobuf.GeneratedMessageV3
 *  com.google.protobuf.GeneratedMessageV3$Builder
 *  com.google.protobuf.GeneratedMessageV3$BuilderParent
 *  com.google.protobuf.GeneratedMessageV3$FieldAccessorTable
 *  com.google.protobuf.GeneratedMessageV3$UnusedPrivateParameter
 *  com.google.protobuf.Internal
 *  com.google.protobuf.Internal$EnumLite
 *  com.google.protobuf.InvalidProtocolBufferException
 *  com.google.protobuf.MapEntry
 *  com.google.protobuf.MapField
 *  com.google.protobuf.Message
 *  com.google.protobuf.Message$Builder
 *  com.google.protobuf.MessageLite
 *  com.google.protobuf.MessageLite$Builder
 *  com.google.protobuf.MessageOrBuilder
 *  com.google.protobuf.Parser
 *  com.google.protobuf.UnknownFieldSet
 *  com.google.protobuf.UnknownFieldSet$Builder
 *  com.google.protobuf.WireFormat$FieldType
 */
package com.huawei.hosscrcpy.protocol;

import com.google.protobuf.AbstractMessage;
import com.google.protobuf.AbstractMessageLite;
import com.google.protobuf.ByteString;
import com.google.protobuf.CodedInputStream;
import com.google.protobuf.CodedOutputStream;
import com.google.protobuf.Descriptors;
import com.google.protobuf.ExtensionRegistry;
import com.google.protobuf.ExtensionRegistryLite;
import com.google.protobuf.GeneratedMessageV3;
import com.google.protobuf.Internal;
import com.google.protobuf.InvalidProtocolBufferException;
import com.google.protobuf.MapEntry;
import com.google.protobuf.MapField;
import com.google.protobuf.Message;
import com.google.protobuf.MessageLite;
import com.google.protobuf.MessageOrBuilder;
import com.google.protobuf.Parser;
import com.google.protobuf.UnknownFieldSet;
import com.google.protobuf.WireFormat;
import com.huawei.hosscrcpy.protocol.e;
import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.util.Map;

public final class Scrcpy {
    private static final Descriptors.Descriptor a;
    private static final GeneratedMessageV3.FieldAccessorTable b;
    private static final Descriptors.Descriptor c;
    private static final GeneratedMessageV3.FieldAccessorTable d;
    private static final Descriptors.Descriptor e;
    private static final GeneratedMessageV3.FieldAccessorTable f;
    private static final Descriptors.Descriptor g;
    private static final GeneratedMessageV3.FieldAccessorTable h;
    private static final Descriptors.Descriptor i;
    private static final GeneratedMessageV3.FieldAccessorTable j;
    private static Descriptors.FileDescriptor k;

    private Scrcpy() {
    }

    private static void k() {
    }

    private static void a(ExtensionRegistry extensionRegistry) {
    }

    public static Descriptors.FileDescriptor a() {
        return k;
    }

    static /* synthetic */ Descriptors.Descriptor d() {
        return c;
    }

    static {
        String[] stringArray = new String[]{"\n\fscrcpy.proto\"\u009a\u0001\n\fReplyMessage\u0012\f\n\u0004data\u0018\u0001 \u0001(\t\u0012\u0012\n\nreply_type\u0018\u0002 \u0001(\u0005\u0012+\n\u0007payload\u0018\u0003 \u0003(\u000b2\u001a.ReplyMessage.PayloadEntry\u001a;\n\fPayloadEntry\u0012\u000b\n\u0003key\u0018\u0001 \u0001(\t\u0012\u001a\n\u0005value\u0018\u0002 \u0001(\u000b2\u000b.ParamValue:\u00028\u0001\"\u0093\u0001\n\nParamValue\u0012\u0011\n\u0007val_int\u0018\u0001 \u0001(\u0003H\u0000\u0012\u0014\n\nval_double\u0018\u0002 \u0001(\u0001H\u0000\u0012\u0014\n\nval_string\u0018\u0003 \u0001(\tH\u0000\u0012\u0012\n\bval_bool\u0018\u0004 \u0001(\bH\u0000\u0012\u0013\n\tval_bytes\u0018\u0005 \u0001(\fH\u0000\u0012\u0013\n\tval_float\u0018\u0006 \u0001(\u0002H\u0000B\b\n\u0006values\"!\n\u000fReplyEndMessage\u0012\u000e\n\u0006result\u0018\u0001 \u0001(\u0005\"\u0007\n\u0005Empty2\u0085\u0001\n\rScrcpyService\u0012\"\n\u0007onStart\u0012\u0006.Empty\u001a\r.ReplyMessage0\u0001\u0012!\n\u0005onEnd\u0012\u0006.Empty\u001a\u0010.ReplyEndMessage\u0012-\n\u0011onRequestIDRFrame\u0012\u0006.Empty\u001a\u0010.ReplyEndMessageb\u0006proto3"};
        k = Descriptors.FileDescriptor.internalBuildGeneratedFileFrom((String[])stringArray, (Descriptors.FileDescriptor[])new Descriptors.FileDescriptor[0]);
        a = (Descriptors.Descriptor)k.getMessageTypes().get(0);
        b = new GeneratedMessageV3.FieldAccessorTable(a, new String[]{"Data", "ReplyType", "Payload"});
        c = (Descriptors.Descriptor)a.getNestedTypes().get(0);
        new GeneratedMessageV3.FieldAccessorTable(c, new String[]{"Key", "Value"});
        e = (Descriptors.Descriptor)k.getMessageTypes().get(1);
        f = new GeneratedMessageV3.FieldAccessorTable(e, new String[]{"ValInt", "ValDouble", "ValString", "ValBool", "ValBytes", "ValFloat", "Values"});
        g = (Descriptors.Descriptor)k.getMessageTypes().get(2);
        h = new GeneratedMessageV3.FieldAccessorTable(g, new String[]{"Result"});
        i = (Descriptors.Descriptor)k.getMessageTypes().get(3);
        j = new GeneratedMessageV3.FieldAccessorTable(i, new String[0]);
    }

    public static final class Empty
    extends GeneratedMessageV3
    implements com.huawei.hosscrcpy.protocol.Scrcpy$a {
        private static final long serialVersionUID = 0L;
        private byte memoizedIsInitialized = (byte)-1;
        private static final Empty DEFAULT_INSTANCE = new Empty();
        private static final Parser<Empty> PARSER = new com.huawei.hosscrcpy.protocol.b();

        private Empty(GeneratedMessageV3.Builder<?> builder) {
            super(builder);
        }

        private Empty() {
        }

        protected final Object newInstance(GeneratedMessageV3.UnusedPrivateParameter unusedPrivateParameter) {
            return new Empty();
        }

        public final UnknownFieldSet getUnknownFields() {
            return this.unknownFields;
        }

        private Empty(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite) {
            this();
            if (extensionRegistryLite == null) {
                throw new NullPointerException();
            }
            UnknownFieldSet.Builder builder = UnknownFieldSet.newBuilder();
            try {
                boolean bl = false;
                block9: while (!bl) {
                    int n2 = codedInputStream.readTag();
                    switch (n2) {
                        case 0: {
                            bl = true;
                            continue block9;
                        }
                    }
                    if (this.parseUnknownField(codedInputStream, builder, extensionRegistryLite, n2)) continue;
                    bl = true;
                }
                return;
            }
            catch (InvalidProtocolBufferException invalidProtocolBufferException) {
                InvalidProtocolBufferException invalidProtocolBufferException2 = invalidProtocolBufferException;
                throw invalidProtocolBufferException.setUnfinishedMessage((MessageLite)this);
            }
            catch (IOException iOException) {
                throw new InvalidProtocolBufferException(iOException).setUnfinishedMessage((MessageLite)this);
            }
            finally {
                this.unknownFields = builder.build();
                this.makeExtensionsImmutable();
            }
        }

        public static final Descriptors.Descriptor getDescriptor() {
            return i;
        }

        protected final GeneratedMessageV3.FieldAccessorTable internalGetFieldAccessorTable() {
            return j.ensureFieldAccessorsInitialized(Empty.class, a.class);
        }

        public final boolean isInitialized() {
            byte by = this.memoizedIsInitialized;
            if (by == 1) {
                return true;
            }
            if (by == 0) {
                return false;
            }
            this.memoizedIsInitialized = 1;
            return true;
        }

        public final void writeTo(CodedOutputStream codedOutputStream) {
            this.unknownFields.writeTo(codedOutputStream);
        }

        public final int getSerializedSize() {
            int n2 = ((AbstractMessage)this).memoizedSize;
            if (n2 != -1) {
                return n2;
            }
            ((AbstractMessage)this).memoizedSize = n2 = 0 + this.unknownFields.getSerializedSize();
            return n2;
        }

        public final boolean equals(Object object) {
            if (object == this) {
                return true;
            }
            if (!(object instanceof Empty)) {
                return super.equals(object);
            }
            object = (Empty)object;
            return this.unknownFields.equals((Object)((GeneratedMessageV3)object).unknownFields);
        }

        public final int hashCode() {
            if (((AbstractMessageLite)this).memoizedHashCode != 0) {
                return ((AbstractMessageLite)this).memoizedHashCode;
            }
            int n2 = 779 + Empty.getDescriptor().hashCode();
            ((AbstractMessageLite)this).memoizedHashCode = n2 = n2 * 29 + this.unknownFields.hashCode();
            return n2;
        }

        public static Empty parseFrom(ByteBuffer byteBuffer) {
            return (Empty)PARSER.parseFrom(byteBuffer);
        }

        public static Empty parseFrom(ByteBuffer byteBuffer, ExtensionRegistryLite extensionRegistryLite) {
            return (Empty)PARSER.parseFrom(byteBuffer, extensionRegistryLite);
        }

        public static Empty parseFrom(ByteString byteString) {
            return (Empty)PARSER.parseFrom(byteString);
        }

        public static Empty parseFrom(ByteString byteString, ExtensionRegistryLite extensionRegistryLite) {
            return (Empty)PARSER.parseFrom(byteString, extensionRegistryLite);
        }

        public static Empty parseFrom(byte[] byArray) {
            return (Empty)PARSER.parseFrom(byArray);
        }

        public static Empty parseFrom(byte[] byArray, ExtensionRegistryLite extensionRegistryLite) {
            return (Empty)PARSER.parseFrom(byArray, extensionRegistryLite);
        }

        public static Empty parseFrom(InputStream inputStream) {
            return (Empty)GeneratedMessageV3.parseWithIOException(PARSER, (InputStream)inputStream);
        }

        public static Empty parseFrom(InputStream inputStream, ExtensionRegistryLite extensionRegistryLite) {
            return (Empty)GeneratedMessageV3.parseWithIOException(PARSER, (InputStream)inputStream, (ExtensionRegistryLite)extensionRegistryLite);
        }

        public static Empty parseDelimitedFrom(InputStream inputStream) {
            return (Empty)GeneratedMessageV3.parseDelimitedWithIOException(PARSER, (InputStream)inputStream);
        }

        public static Empty parseDelimitedFrom(InputStream inputStream, ExtensionRegistryLite extensionRegistryLite) {
            return (Empty)GeneratedMessageV3.parseDelimitedWithIOException(PARSER, (InputStream)inputStream, (ExtensionRegistryLite)extensionRegistryLite);
        }

        public static Empty parseFrom(CodedInputStream codedInputStream) {
            return (Empty)GeneratedMessageV3.parseWithIOException(PARSER, (CodedInputStream)codedInputStream);
        }

        public static Empty parseFrom(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite) {
            return (Empty)GeneratedMessageV3.parseWithIOException(PARSER, (CodedInputStream)codedInputStream, (ExtensionRegistryLite)extensionRegistryLite);
        }

        public final a newBuilderForType() {
            return Empty.newBuilder();
        }

        public static a newBuilder() {
            return DEFAULT_INSTANCE.toBuilder();
        }

        public static a newBuilder(Empty empty) {
            return DEFAULT_INSTANCE.toBuilder().a(empty);
        }

        public final a toBuilder() {
            if (this == DEFAULT_INSTANCE) {
                return new a(0);
            }
            return new a(0).a(this);
        }

        protected final a newBuilderForType(GeneratedMessageV3.BuilderParent object) {
            object = new a((GeneratedMessageV3.BuilderParent)object, 0);
            return object;
        }

        public static Empty getDefaultInstance() {
            return DEFAULT_INSTANCE;
        }

        public static Parser<Empty> parser() {
            return PARSER;
        }

        public final Parser<Empty> getParserForType() {
            return PARSER;
        }

        public final Empty getDefaultInstanceForType() {
            return DEFAULT_INSTANCE;
        }

        /* synthetic */ Empty(GeneratedMessageV3.Builder builder, com.huawei.hosscrcpy.protocol.a a2) {
            this(builder);
        }

        /* synthetic */ Empty(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite, com.huawei.hosscrcpy.protocol.a a2) {
            this(codedInputStream, extensionRegistryLite);
        }

        public static final class a
        extends GeneratedMessageV3.Builder<a>
        implements com.huawei.hosscrcpy.protocol.Scrcpy$a {
            private static Descriptors.Descriptor a() {
                return i;
            }

            protected final GeneratedMessageV3.FieldAccessorTable internalGetFieldAccessorTable() {
                return j.ensureFieldAccessorsInitialized(Empty.class, a.class);
            }

            private a() {
                alwaysUseFieldBuilders;
            }

            private a(GeneratedMessageV3.BuilderParent builderParent) {
                super(builderParent);
                alwaysUseFieldBuilders;
            }

            private static void b() {
                alwaysUseFieldBuilders;
            }

            private a c() {
                super.clear();
                return this;
            }

            public final Descriptors.Descriptor getDescriptorForType() {
                return i;
            }

            private static Empty d() {
                return Empty.getDefaultInstance();
            }

            private Empty e() {
                Empty empty = this.f();
                if (!empty.isInitialized()) {
                    throw com.huawei.hosscrcpy.protocol.Scrcpy$Empty$a.newUninitializedMessageException((Message)empty);
                }
                return empty;
            }

            private Empty f() {
                Empty empty = new Empty(this, null);
                this.onBuilt();
                return empty;
            }

            private a g() {
                return (a)super.clone();
            }

            private a a(Descriptors.FieldDescriptor fieldDescriptor, Object object) {
                return (a)super.setField(fieldDescriptor, object);
            }

            private a a(Descriptors.FieldDescriptor fieldDescriptor) {
                return (a)super.clearField(fieldDescriptor);
            }

            private a a(Descriptors.OneofDescriptor oneofDescriptor) {
                return (a)super.clearOneof(oneofDescriptor);
            }

            private a a(Descriptors.FieldDescriptor fieldDescriptor, int n2, Object object) {
                return (a)super.setRepeatedField(fieldDescriptor, n2, object);
            }

            private a b(Descriptors.FieldDescriptor fieldDescriptor, Object object) {
                return (a)super.addRepeatedField(fieldDescriptor, object);
            }

            private a a(Message message) {
                if (message instanceof Empty) {
                    return this.a((Empty)message);
                }
                super.mergeFrom(message);
                return this;
            }

            public final a a(Empty empty) {
                if (empty == Empty.getDefaultInstance()) {
                    return this;
                }
                this.b(empty.unknownFields);
                this.onChanged();
                return this;
            }

            public final boolean isInitialized() {
                return true;
            }

            private a a(CodedInputStream object, ExtensionRegistryLite extensionRegistryLite) {
                Empty empty = null;
                try {
                    empty = (Empty)PARSER.parsePartialFrom(object, extensionRegistryLite);
                }
                catch (InvalidProtocolBufferException invalidProtocolBufferException) {
                    object = invalidProtocolBufferException;
                    empty = (Empty)invalidProtocolBufferException.getUnfinishedMessage();
                    throw object.unwrapIOException();
                }
                finally {
                    if (empty != null) {
                        this.a(empty);
                    }
                }
                return this;
            }

            private a a(UnknownFieldSet unknownFieldSet) {
                return (a)super.setUnknownFields(unknownFieldSet);
            }

            private a b(UnknownFieldSet unknownFieldSet) {
                return (a)super.mergeUnknownFields(unknownFieldSet);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder mergeUnknownFields(UnknownFieldSet unknownFieldSet) {
                return this.b(unknownFieldSet);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder setUnknownFields(UnknownFieldSet unknownFieldSet) {
                return this.a(unknownFieldSet);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder addRepeatedField(Descriptors.FieldDescriptor fieldDescriptor, Object object) {
                return this.b(fieldDescriptor, object);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder setRepeatedField(Descriptors.FieldDescriptor fieldDescriptor, int n2, Object object) {
                return this.a(fieldDescriptor, n2, object);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder clearOneof(Descriptors.OneofDescriptor oneofDescriptor) {
                return this.a(oneofDescriptor);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder clearField(Descriptors.FieldDescriptor fieldDescriptor) {
                return this.a(fieldDescriptor);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder setField(Descriptors.FieldDescriptor fieldDescriptor, Object object) {
                return this.a(fieldDescriptor, object);
            }

            public final /* synthetic */ AbstractMessage.Builder mergeUnknownFields(UnknownFieldSet unknownFieldSet) {
                return this.b(unknownFieldSet);
            }

            public final /* synthetic */ AbstractMessage.Builder mergeFrom(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite) {
                return this.a(codedInputStream, extensionRegistryLite);
            }

            public final /* synthetic */ AbstractMessage.Builder mergeFrom(Message message) {
                return this.a(message);
            }

            public final /* synthetic */ AbstractMessage.Builder clearOneof(Descriptors.OneofDescriptor oneofDescriptor) {
                return this.a(oneofDescriptor);
            }

            public final /* synthetic */ Message.Builder mergeUnknownFields(UnknownFieldSet unknownFieldSet) {
                return this.b(unknownFieldSet);
            }

            public final /* synthetic */ Message.Builder setUnknownFields(UnknownFieldSet unknownFieldSet) {
                return this.a(unknownFieldSet);
            }

            public final /* synthetic */ Message.Builder addRepeatedField(Descriptors.FieldDescriptor fieldDescriptor, Object object) {
                return this.b(fieldDescriptor, object);
            }

            public final /* synthetic */ Message.Builder setRepeatedField(Descriptors.FieldDescriptor fieldDescriptor, int n2, Object object) {
                return this.a(fieldDescriptor, n2, object);
            }

            public final /* synthetic */ Message.Builder clearOneof(Descriptors.OneofDescriptor oneofDescriptor) {
                return this.a(oneofDescriptor);
            }

            public final /* synthetic */ Message.Builder clearField(Descriptors.FieldDescriptor fieldDescriptor) {
                return this.a(fieldDescriptor);
            }

            public final /* synthetic */ Message.Builder setField(Descriptors.FieldDescriptor fieldDescriptor, Object object) {
                return this.a(fieldDescriptor, object);
            }

            public final /* synthetic */ Message.Builder mergeFrom(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite) {
                return this.a(codedInputStream, extensionRegistryLite);
            }

            public final /* synthetic */ Message buildPartial() {
                return this.f();
            }

            public final /* synthetic */ Message build() {
                return this.e();
            }

            public final /* synthetic */ Message.Builder mergeFrom(Message message) {
                return this.a(message);
            }

            public final /* synthetic */ MessageLite.Builder mergeFrom(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite) {
                return this.a(codedInputStream, extensionRegistryLite);
            }

            public final /* synthetic */ MessageLite buildPartial() {
                return this.f();
            }

            public final /* synthetic */ MessageLite build() {
                return this.e();
            }

            public final /* synthetic */ MessageLite getDefaultInstanceForType() {
                return Empty.getDefaultInstance();
            }

            public final /* synthetic */ Message getDefaultInstanceForType() {
                return Empty.getDefaultInstance();
            }

            public final /* synthetic */ AbstractMessageLite.Builder mergeFrom(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite) {
                return this.a(codedInputStream, extensionRegistryLite);
            }

            /* synthetic */ a(byte by) {
                this();
            }

            /* synthetic */ a(GeneratedMessageV3.BuilderParent builderParent, byte by) {
                this(builderParent);
            }
        }
    }

    public static interface a
    extends MessageOrBuilder {
    }

    public static final class ReplyEndMessage
    extends GeneratedMessageV3
    implements c {
        private static final long serialVersionUID = 0L;
        public static final int RESULT_FIELD_NUMBER = 1;
        private int result_;
        private byte memoizedIsInitialized = (byte)-1;
        private static final ReplyEndMessage DEFAULT_INSTANCE = new ReplyEndMessage();
        private static final Parser<ReplyEndMessage> PARSER = new com.huawei.hosscrcpy.protocol.d();

        private ReplyEndMessage(GeneratedMessageV3.Builder<?> builder) {
            super(builder);
        }

        private ReplyEndMessage() {
        }

        protected final Object newInstance(GeneratedMessageV3.UnusedPrivateParameter unusedPrivateParameter) {
            return new ReplyEndMessage();
        }

        public final UnknownFieldSet getUnknownFields() {
            return this.unknownFields;
        }

        private ReplyEndMessage(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite) {
            this();
            if (extensionRegistryLite == null) {
                throw new NullPointerException();
            }
            UnknownFieldSet.Builder builder = UnknownFieldSet.newBuilder();
            try {
                boolean bl = false;
                block10: while (!bl) {
                    int n2 = codedInputStream.readTag();
                    switch (n2) {
                        case 0: {
                            bl = true;
                            continue block10;
                        }
                        case 8: {
                            this.result_ = codedInputStream.readInt32();
                            continue block10;
                        }
                    }
                    if (this.parseUnknownField(codedInputStream, builder, extensionRegistryLite, n2)) continue;
                    bl = true;
                }
                return;
            }
            catch (InvalidProtocolBufferException invalidProtocolBufferException) {
                InvalidProtocolBufferException invalidProtocolBufferException2 = invalidProtocolBufferException;
                throw invalidProtocolBufferException.setUnfinishedMessage((MessageLite)this);
            }
            catch (IOException iOException) {
                throw new InvalidProtocolBufferException(iOException).setUnfinishedMessage((MessageLite)this);
            }
            finally {
                this.unknownFields = builder.build();
                this.makeExtensionsImmutable();
            }
        }

        public static final Descriptors.Descriptor getDescriptor() {
            return g;
        }

        protected final GeneratedMessageV3.FieldAccessorTable internalGetFieldAccessorTable() {
            return h.ensureFieldAccessorsInitialized(ReplyEndMessage.class, a.class);
        }

        @Override
        public final int getResult() {
            return this.result_;
        }

        public final boolean isInitialized() {
            byte by = this.memoizedIsInitialized;
            if (by == 1) {
                return true;
            }
            if (by == 0) {
                return false;
            }
            this.memoizedIsInitialized = 1;
            return true;
        }

        public final void writeTo(CodedOutputStream codedOutputStream) {
            if (this.result_ != 0) {
                codedOutputStream.writeInt32(1, this.result_);
            }
            this.unknownFields.writeTo(codedOutputStream);
        }

        public final int getSerializedSize() {
            int n2 = ((AbstractMessage)this).memoizedSize;
            if (n2 != -1) {
                return n2;
            }
            n2 = 0;
            if (this.result_ != 0) {
                n2 = 0 + CodedOutputStream.computeInt32Size((int)1, (int)this.result_);
            }
            ((AbstractMessage)this).memoizedSize = n2 += this.unknownFields.getSerializedSize();
            return n2;
        }

        public final boolean equals(Object object) {
            if (object == this) {
                return true;
            }
            if (!(object instanceof ReplyEndMessage)) {
                return super.equals(object);
            }
            object = (ReplyEndMessage)object;
            if (this.getResult() != ((ReplyEndMessage)object).getResult()) {
                return false;
            }
            return this.unknownFields.equals((Object)((GeneratedMessageV3)object).unknownFields);
        }

        public final int hashCode() {
            if (((AbstractMessageLite)this).memoizedHashCode != 0) {
                return ((AbstractMessageLite)this).memoizedHashCode;
            }
            int n2 = 779 + ReplyEndMessage.getDescriptor().hashCode();
            n2 = n2 * 37 + 1;
            n2 = n2 * 53 + this.getResult();
            ((AbstractMessageLite)this).memoizedHashCode = n2 = n2 * 29 + this.unknownFields.hashCode();
            return n2;
        }

        public static ReplyEndMessage parseFrom(ByteBuffer byteBuffer) {
            return (ReplyEndMessage)PARSER.parseFrom(byteBuffer);
        }

        public static ReplyEndMessage parseFrom(ByteBuffer byteBuffer, ExtensionRegistryLite extensionRegistryLite) {
            return (ReplyEndMessage)PARSER.parseFrom(byteBuffer, extensionRegistryLite);
        }

        public static ReplyEndMessage parseFrom(ByteString byteString) {
            return (ReplyEndMessage)PARSER.parseFrom(byteString);
        }

        public static ReplyEndMessage parseFrom(ByteString byteString, ExtensionRegistryLite extensionRegistryLite) {
            return (ReplyEndMessage)PARSER.parseFrom(byteString, extensionRegistryLite);
        }

        public static ReplyEndMessage parseFrom(byte[] byArray) {
            return (ReplyEndMessage)PARSER.parseFrom(byArray);
        }

        public static ReplyEndMessage parseFrom(byte[] byArray, ExtensionRegistryLite extensionRegistryLite) {
            return (ReplyEndMessage)PARSER.parseFrom(byArray, extensionRegistryLite);
        }

        public static ReplyEndMessage parseFrom(InputStream inputStream) {
            return (ReplyEndMessage)GeneratedMessageV3.parseWithIOException(PARSER, (InputStream)inputStream);
        }

        public static ReplyEndMessage parseFrom(InputStream inputStream, ExtensionRegistryLite extensionRegistryLite) {
            return (ReplyEndMessage)GeneratedMessageV3.parseWithIOException(PARSER, (InputStream)inputStream, (ExtensionRegistryLite)extensionRegistryLite);
        }

        public static ReplyEndMessage parseDelimitedFrom(InputStream inputStream) {
            return (ReplyEndMessage)GeneratedMessageV3.parseDelimitedWithIOException(PARSER, (InputStream)inputStream);
        }

        public static ReplyEndMessage parseDelimitedFrom(InputStream inputStream, ExtensionRegistryLite extensionRegistryLite) {
            return (ReplyEndMessage)GeneratedMessageV3.parseDelimitedWithIOException(PARSER, (InputStream)inputStream, (ExtensionRegistryLite)extensionRegistryLite);
        }

        public static ReplyEndMessage parseFrom(CodedInputStream codedInputStream) {
            return (ReplyEndMessage)GeneratedMessageV3.parseWithIOException(PARSER, (CodedInputStream)codedInputStream);
        }

        public static ReplyEndMessage parseFrom(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite) {
            return (ReplyEndMessage)GeneratedMessageV3.parseWithIOException(PARSER, (CodedInputStream)codedInputStream, (ExtensionRegistryLite)extensionRegistryLite);
        }

        public final a newBuilderForType() {
            return ReplyEndMessage.newBuilder();
        }

        public static a newBuilder() {
            return DEFAULT_INSTANCE.toBuilder();
        }

        public static a newBuilder(ReplyEndMessage replyEndMessage) {
            return DEFAULT_INSTANCE.toBuilder().a(replyEndMessage);
        }

        public final a toBuilder() {
            if (this == DEFAULT_INSTANCE) {
                return new a(0);
            }
            return new a(0).a(this);
        }

        protected final a newBuilderForType(GeneratedMessageV3.BuilderParent object) {
            object = new a((GeneratedMessageV3.BuilderParent)object, 0);
            return object;
        }

        public static ReplyEndMessage getDefaultInstance() {
            return DEFAULT_INSTANCE;
        }

        public static Parser<ReplyEndMessage> parser() {
            return PARSER;
        }

        public final Parser<ReplyEndMessage> getParserForType() {
            return PARSER;
        }

        public final ReplyEndMessage getDefaultInstanceForType() {
            return DEFAULT_INSTANCE;
        }

        /* synthetic */ ReplyEndMessage(GeneratedMessageV3.Builder builder, com.huawei.hosscrcpy.protocol.a a2) {
            this(builder);
        }

        /* synthetic */ ReplyEndMessage(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite, com.huawei.hosscrcpy.protocol.a a2) {
            this(codedInputStream, extensionRegistryLite);
        }

        public static final class a
        extends GeneratedMessageV3.Builder<a>
        implements c {
            private int a;

            private static Descriptors.Descriptor a() {
                return g;
            }

            protected final GeneratedMessageV3.FieldAccessorTable internalGetFieldAccessorTable() {
                return h.ensureFieldAccessorsInitialized(ReplyEndMessage.class, a.class);
            }

            private a() {
                alwaysUseFieldBuilders;
            }

            private a(GeneratedMessageV3.BuilderParent builderParent) {
                super(builderParent);
                alwaysUseFieldBuilders;
            }

            private static void b() {
                alwaysUseFieldBuilders;
            }

            private a c() {
                super.clear();
                this.a = 0;
                return this;
            }

            public final Descriptors.Descriptor getDescriptorForType() {
                return g;
            }

            private static ReplyEndMessage d() {
                return ReplyEndMessage.getDefaultInstance();
            }

            private ReplyEndMessage e() {
                ReplyEndMessage replyEndMessage = this.f();
                if (!replyEndMessage.isInitialized()) {
                    throw com.huawei.hosscrcpy.protocol.Scrcpy$ReplyEndMessage$a.newUninitializedMessageException((Message)replyEndMessage);
                }
                return replyEndMessage;
            }

            private ReplyEndMessage f() {
                ReplyEndMessage replyEndMessage = new ReplyEndMessage(this, null);
                replyEndMessage.result_ = this.a;
                this.onBuilt();
                return replyEndMessage;
            }

            private a g() {
                return (a)super.clone();
            }

            private a a(Descriptors.FieldDescriptor fieldDescriptor, Object object) {
                return (a)super.setField(fieldDescriptor, object);
            }

            private a a(Descriptors.FieldDescriptor fieldDescriptor) {
                return (a)super.clearField(fieldDescriptor);
            }

            private a a(Descriptors.OneofDescriptor oneofDescriptor) {
                return (a)super.clearOneof(oneofDescriptor);
            }

            private a a(Descriptors.FieldDescriptor fieldDescriptor, int n2, Object object) {
                return (a)super.setRepeatedField(fieldDescriptor, n2, object);
            }

            private a b(Descriptors.FieldDescriptor fieldDescriptor, Object object) {
                return (a)super.addRepeatedField(fieldDescriptor, object);
            }

            private a a(Message message) {
                if (message instanceof ReplyEndMessage) {
                    return this.a((ReplyEndMessage)message);
                }
                super.mergeFrom(message);
                return this;
            }

            public final a a(ReplyEndMessage replyEndMessage) {
                if (replyEndMessage == ReplyEndMessage.getDefaultInstance()) {
                    return this;
                }
                if (replyEndMessage.getResult() != 0) {
                    this.a(replyEndMessage.getResult());
                }
                this.b(replyEndMessage.unknownFields);
                this.onChanged();
                return this;
            }

            public final boolean isInitialized() {
                return true;
            }

            private a a(CodedInputStream object, ExtensionRegistryLite extensionRegistryLite) {
                ReplyEndMessage replyEndMessage = null;
                try {
                    replyEndMessage = (ReplyEndMessage)PARSER.parsePartialFrom(object, extensionRegistryLite);
                }
                catch (InvalidProtocolBufferException invalidProtocolBufferException) {
                    object = invalidProtocolBufferException;
                    replyEndMessage = (ReplyEndMessage)invalidProtocolBufferException.getUnfinishedMessage();
                    throw object.unwrapIOException();
                }
                finally {
                    if (replyEndMessage != null) {
                        this.a(replyEndMessage);
                    }
                }
                return this;
            }

            @Override
            public final int getResult() {
                return this.a;
            }

            private a a(int n2) {
                this.a = n2;
                this.onChanged();
                return this;
            }

            private a h() {
                this.a = 0;
                this.onChanged();
                return this;
            }

            private a a(UnknownFieldSet unknownFieldSet) {
                return (a)super.setUnknownFields(unknownFieldSet);
            }

            private a b(UnknownFieldSet unknownFieldSet) {
                return (a)super.mergeUnknownFields(unknownFieldSet);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder mergeUnknownFields(UnknownFieldSet unknownFieldSet) {
                return this.b(unknownFieldSet);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder setUnknownFields(UnknownFieldSet unknownFieldSet) {
                return this.a(unknownFieldSet);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder addRepeatedField(Descriptors.FieldDescriptor fieldDescriptor, Object object) {
                return this.b(fieldDescriptor, object);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder setRepeatedField(Descriptors.FieldDescriptor fieldDescriptor, int n2, Object object) {
                return this.a(fieldDescriptor, n2, object);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder clearOneof(Descriptors.OneofDescriptor oneofDescriptor) {
                return this.a(oneofDescriptor);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder clearField(Descriptors.FieldDescriptor fieldDescriptor) {
                return this.a(fieldDescriptor);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder setField(Descriptors.FieldDescriptor fieldDescriptor, Object object) {
                return this.a(fieldDescriptor, object);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder clear() {
                return this.c();
            }

            public final /* synthetic */ AbstractMessage.Builder mergeUnknownFields(UnknownFieldSet unknownFieldSet) {
                return this.b(unknownFieldSet);
            }

            public final /* synthetic */ AbstractMessage.Builder mergeFrom(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite) {
                return this.a(codedInputStream, extensionRegistryLite);
            }

            public final /* synthetic */ AbstractMessage.Builder mergeFrom(Message message) {
                return this.a(message);
            }

            public final /* synthetic */ AbstractMessage.Builder clear() {
                return this.c();
            }

            public final /* synthetic */ AbstractMessage.Builder clearOneof(Descriptors.OneofDescriptor oneofDescriptor) {
                return this.a(oneofDescriptor);
            }

            public final /* synthetic */ Message.Builder mergeUnknownFields(UnknownFieldSet unknownFieldSet) {
                return this.b(unknownFieldSet);
            }

            public final /* synthetic */ Message.Builder setUnknownFields(UnknownFieldSet unknownFieldSet) {
                return this.a(unknownFieldSet);
            }

            public final /* synthetic */ Message.Builder addRepeatedField(Descriptors.FieldDescriptor fieldDescriptor, Object object) {
                return this.b(fieldDescriptor, object);
            }

            public final /* synthetic */ Message.Builder setRepeatedField(Descriptors.FieldDescriptor fieldDescriptor, int n2, Object object) {
                return this.a(fieldDescriptor, n2, object);
            }

            public final /* synthetic */ Message.Builder clearOneof(Descriptors.OneofDescriptor oneofDescriptor) {
                return this.a(oneofDescriptor);
            }

            public final /* synthetic */ Message.Builder clearField(Descriptors.FieldDescriptor fieldDescriptor) {
                return this.a(fieldDescriptor);
            }

            public final /* synthetic */ Message.Builder setField(Descriptors.FieldDescriptor fieldDescriptor, Object object) {
                return this.a(fieldDescriptor, object);
            }

            public final /* synthetic */ Message.Builder mergeFrom(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite) {
                return this.a(codedInputStream, extensionRegistryLite);
            }

            public final /* synthetic */ Message buildPartial() {
                return this.f();
            }

            public final /* synthetic */ Message build() {
                return this.e();
            }

            public final /* synthetic */ Message.Builder mergeFrom(Message message) {
                return this.a(message);
            }

            public final /* synthetic */ Message.Builder clear() {
                return this.c();
            }

            public final /* synthetic */ MessageLite.Builder mergeFrom(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite) {
                return this.a(codedInputStream, extensionRegistryLite);
            }

            public final /* synthetic */ MessageLite buildPartial() {
                return this.f();
            }

            public final /* synthetic */ MessageLite build() {
                return this.e();
            }

            public final /* synthetic */ MessageLite.Builder clear() {
                return this.c();
            }

            public final /* synthetic */ MessageLite getDefaultInstanceForType() {
                return ReplyEndMessage.getDefaultInstance();
            }

            public final /* synthetic */ Message getDefaultInstanceForType() {
                return ReplyEndMessage.getDefaultInstance();
            }

            public final /* synthetic */ AbstractMessageLite.Builder mergeFrom(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite) {
                return this.a(codedInputStream, extensionRegistryLite);
            }

            /* synthetic */ a(byte by) {
                this();
            }

            /* synthetic */ a(GeneratedMessageV3.BuilderParent builderParent, byte by) {
                this(builderParent);
            }
        }
    }

    public static interface c
    extends MessageOrBuilder {
        public int getResult();
    }

    public static final class ParamValue
    extends GeneratedMessageV3
    implements com.huawei.hosscrcpy.protocol.Scrcpy$b {
        private static final long serialVersionUID = 0L;
        private int valuesCase_ = 0;
        private Object values_;
        public static final int VAL_INT_FIELD_NUMBER = 1;
        public static final int VAL_DOUBLE_FIELD_NUMBER = 2;
        public static final int VAL_STRING_FIELD_NUMBER = 3;
        public static final int VAL_BOOL_FIELD_NUMBER = 4;
        public static final int VAL_BYTES_FIELD_NUMBER = 5;
        public static final int VAL_FLOAT_FIELD_NUMBER = 6;
        private byte memoizedIsInitialized = (byte)-1;
        private static final ParamValue DEFAULT_INSTANCE = new ParamValue();
        private static final Parser<ParamValue> PARSER = new com.huawei.hosscrcpy.protocol.c();

        private ParamValue(GeneratedMessageV3.Builder<?> builder) {
            super(builder);
        }

        private ParamValue() {
        }

        protected final Object newInstance(GeneratedMessageV3.UnusedPrivateParameter unusedPrivateParameter) {
            return new ParamValue();
        }

        public final UnknownFieldSet getUnknownFields() {
            return this.unknownFields;
        }

        private ParamValue(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite) {
            this();
            if (extensionRegistryLite == null) {
                throw new NullPointerException();
            }
            UnknownFieldSet.Builder builder = UnknownFieldSet.newBuilder();
            try {
                boolean bl = false;
                block15: while (!bl) {
                    int n2 = codedInputStream.readTag();
                    switch (n2) {
                        case 0: {
                            bl = true;
                            continue block15;
                        }
                        case 8: {
                            this.valuesCase_ = 1;
                            this.values_ = codedInputStream.readInt64();
                            continue block15;
                        }
                        case 17: {
                            this.valuesCase_ = 2;
                            this.values_ = codedInputStream.readDouble();
                            continue block15;
                        }
                        case 26: {
                            String string = codedInputStream.readStringRequireUtf8();
                            this.valuesCase_ = 3;
                            this.values_ = string;
                            continue block15;
                        }
                        case 32: {
                            this.valuesCase_ = 4;
                            this.values_ = codedInputStream.readBool();
                            continue block15;
                        }
                        case 42: {
                            this.valuesCase_ = 5;
                            this.values_ = codedInputStream.readBytes();
                            continue block15;
                        }
                        case 53: {
                            this.valuesCase_ = 6;
                            this.values_ = Float.valueOf(codedInputStream.readFloat());
                            continue block15;
                        }
                    }
                    if (this.parseUnknownField(codedInputStream, builder, extensionRegistryLite, n2)) continue;
                    bl = true;
                }
                return;
            }
            catch (InvalidProtocolBufferException invalidProtocolBufferException) {
                InvalidProtocolBufferException invalidProtocolBufferException2 = invalidProtocolBufferException;
                throw invalidProtocolBufferException.setUnfinishedMessage((MessageLite)this);
            }
            catch (IOException iOException) {
                throw new InvalidProtocolBufferException(iOException).setUnfinishedMessage((MessageLite)this);
            }
            finally {
                this.unknownFields = builder.build();
                this.makeExtensionsImmutable();
            }
        }

        public static final Descriptors.Descriptor getDescriptor() {
            return e;
        }

        protected final GeneratedMessageV3.FieldAccessorTable internalGetFieldAccessorTable() {
            return f.ensureFieldAccessorsInitialized(ParamValue.class, a.class);
        }

        @Override
        public final b getValuesCase() {
            return b.a(this.valuesCase_);
        }

        @Override
        public final long getValInt() {
            if (this.valuesCase_ == 1) {
                return (Long)this.values_;
            }
            return 0L;
        }

        @Override
        public final double getValDouble() {
            if (this.valuesCase_ == 2) {
                return (Double)this.values_;
            }
            return 0.0;
        }

        @Override
        public final String getValString() {
            Object object = "";
            if (this.valuesCase_ == 3) {
                object = this.values_;
            }
            if (object instanceof String) {
                return (String)object;
            }
            object = (ByteString)object;
            object = object.toStringUtf8();
            if (this.valuesCase_ == 3) {
                this.values_ = object;
            }
            return object;
        }

        @Override
        public final ByteString getValStringBytes() {
            Object object = "";
            if (this.valuesCase_ == 3) {
                object = this.values_;
            }
            if (object instanceof String) {
                object = ByteString.copyFromUtf8((String)((String)object));
                if (this.valuesCase_ == 3) {
                    this.values_ = object;
                }
                return object;
            }
            return (ByteString)object;
        }

        @Override
        public final boolean getValBool() {
            if (this.valuesCase_ == 4) {
                return (Boolean)this.values_;
            }
            return false;
        }

        @Override
        public final ByteString getValBytes() {
            if (this.valuesCase_ == 5) {
                return (ByteString)this.values_;
            }
            return ByteString.EMPTY;
        }

        @Override
        public final float getValFloat() {
            if (this.valuesCase_ == 6) {
                return ((Float)this.values_).floatValue();
            }
            return 0.0f;
        }

        public final boolean isInitialized() {
            byte by = this.memoizedIsInitialized;
            if (by == 1) {
                return true;
            }
            if (by == 0) {
                return false;
            }
            this.memoizedIsInitialized = 1;
            return true;
        }

        public final void writeTo(CodedOutputStream codedOutputStream) {
            if (this.valuesCase_ == 1) {
                codedOutputStream.writeInt64(1, ((Long)this.values_).longValue());
            }
            if (this.valuesCase_ == 2) {
                codedOutputStream.writeDouble(2, ((Double)this.values_).doubleValue());
            }
            if (this.valuesCase_ == 3) {
                GeneratedMessageV3.writeString((CodedOutputStream)codedOutputStream, (int)3, (Object)this.values_);
            }
            if (this.valuesCase_ == 4) {
                codedOutputStream.writeBool(4, ((Boolean)this.values_).booleanValue());
            }
            if (this.valuesCase_ == 5) {
                codedOutputStream.writeBytes(5, (ByteString)this.values_);
            }
            if (this.valuesCase_ == 6) {
                codedOutputStream.writeFloat(6, ((Float)this.values_).floatValue());
            }
            this.unknownFields.writeTo(codedOutputStream);
        }

        public final int getSerializedSize() {
            int n2 = ((AbstractMessage)this).memoizedSize;
            if (n2 != -1) {
                return n2;
            }
            n2 = 0;
            if (this.valuesCase_ == 1) {
                n2 = 0 + CodedOutputStream.computeInt64Size((int)1, (long)((Long)this.values_));
            }
            if (this.valuesCase_ == 2) {
                n2 += CodedOutputStream.computeDoubleSize((int)2, (double)((Double)this.values_));
            }
            if (this.valuesCase_ == 3) {
                n2 += GeneratedMessageV3.computeStringSize((int)3, (Object)this.values_);
            }
            if (this.valuesCase_ == 4) {
                n2 += CodedOutputStream.computeBoolSize((int)4, (boolean)((Boolean)this.values_));
            }
            if (this.valuesCase_ == 5) {
                n2 += CodedOutputStream.computeBytesSize((int)5, (ByteString)((ByteString)this.values_));
            }
            if (this.valuesCase_ == 6) {
                n2 += CodedOutputStream.computeFloatSize((int)6, (float)((Float)this.values_).floatValue());
            }
            ((AbstractMessage)this).memoizedSize = n2 += this.unknownFields.getSerializedSize();
            return n2;
        }

        public final boolean equals(Object object) {
            if (object == this) {
                return true;
            }
            if (!(object instanceof ParamValue)) {
                return super.equals(object);
            }
            object = (ParamValue)object;
            if (!this.getValuesCase().equals((Object)((ParamValue)object).getValuesCase())) {
                return false;
            }
            switch (this.valuesCase_) {
                case 1: {
                    if (this.getValInt() == ((ParamValue)object).getValInt()) break;
                    return false;
                }
                case 2: {
                    if (Double.doubleToLongBits(this.getValDouble()) == Double.doubleToLongBits(((ParamValue)object).getValDouble())) break;
                    return false;
                }
                case 3: {
                    if (this.getValString().equals(((ParamValue)object).getValString())) break;
                    return false;
                }
                case 4: {
                    if (this.getValBool() == ((ParamValue)object).getValBool()) break;
                    return false;
                }
                case 5: {
                    if (this.getValBytes().equals((Object)((ParamValue)object).getValBytes())) break;
                    return false;
                }
                case 6: {
                    if (Float.floatToIntBits(this.getValFloat()) == Float.floatToIntBits(((ParamValue)object).getValFloat())) break;
                    return false;
                }
            }
            return this.unknownFields.equals((Object)((GeneratedMessageV3)object).unknownFields);
        }

        public final int hashCode() {
            if (((AbstractMessageLite)this).memoizedHashCode != 0) {
                return ((AbstractMessageLite)this).memoizedHashCode;
            }
            int n2 = 779 + ParamValue.getDescriptor().hashCode();
            switch (this.valuesCase_) {
                case 1: {
                    n2 = n2 * 37 + 1;
                    n2 = n2 * 53 + Internal.hashLong((long)this.getValInt());
                    break;
                }
                case 2: {
                    n2 = n2 * 37 + 2;
                    n2 = n2 * 53 + Internal.hashLong((long)Double.doubleToLongBits(this.getValDouble()));
                    break;
                }
                case 3: {
                    n2 = n2 * 37 + 3;
                    n2 = n2 * 53 + this.getValString().hashCode();
                    break;
                }
                case 4: {
                    n2 = n2 * 37 + 4;
                    n2 = n2 * 53 + Internal.hashBoolean((boolean)this.getValBool());
                    break;
                }
                case 5: {
                    n2 = n2 * 37 + 5;
                    n2 = n2 * 53 + this.getValBytes().hashCode();
                    break;
                }
                case 6: {
                    n2 = n2 * 37 + 6;
                    n2 = n2 * 53 + Float.floatToIntBits(this.getValFloat());
                }
            }
            ((AbstractMessageLite)this).memoizedHashCode = n2 = n2 * 29 + this.unknownFields.hashCode();
            return n2;
        }

        public static ParamValue parseFrom(ByteBuffer byteBuffer) {
            return (ParamValue)PARSER.parseFrom(byteBuffer);
        }

        public static ParamValue parseFrom(ByteBuffer byteBuffer, ExtensionRegistryLite extensionRegistryLite) {
            return (ParamValue)PARSER.parseFrom(byteBuffer, extensionRegistryLite);
        }

        public static ParamValue parseFrom(ByteString byteString) {
            return (ParamValue)PARSER.parseFrom(byteString);
        }

        public static ParamValue parseFrom(ByteString byteString, ExtensionRegistryLite extensionRegistryLite) {
            return (ParamValue)PARSER.parseFrom(byteString, extensionRegistryLite);
        }

        public static ParamValue parseFrom(byte[] byArray) {
            return (ParamValue)PARSER.parseFrom(byArray);
        }

        public static ParamValue parseFrom(byte[] byArray, ExtensionRegistryLite extensionRegistryLite) {
            return (ParamValue)PARSER.parseFrom(byArray, extensionRegistryLite);
        }

        public static ParamValue parseFrom(InputStream inputStream) {
            return (ParamValue)GeneratedMessageV3.parseWithIOException(PARSER, (InputStream)inputStream);
        }

        public static ParamValue parseFrom(InputStream inputStream, ExtensionRegistryLite extensionRegistryLite) {
            return (ParamValue)GeneratedMessageV3.parseWithIOException(PARSER, (InputStream)inputStream, (ExtensionRegistryLite)extensionRegistryLite);
        }

        public static ParamValue parseDelimitedFrom(InputStream inputStream) {
            return (ParamValue)GeneratedMessageV3.parseDelimitedWithIOException(PARSER, (InputStream)inputStream);
        }

        public static ParamValue parseDelimitedFrom(InputStream inputStream, ExtensionRegistryLite extensionRegistryLite) {
            return (ParamValue)GeneratedMessageV3.parseDelimitedWithIOException(PARSER, (InputStream)inputStream, (ExtensionRegistryLite)extensionRegistryLite);
        }

        public static ParamValue parseFrom(CodedInputStream codedInputStream) {
            return (ParamValue)GeneratedMessageV3.parseWithIOException(PARSER, (CodedInputStream)codedInputStream);
        }

        public static ParamValue parseFrom(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite) {
            return (ParamValue)GeneratedMessageV3.parseWithIOException(PARSER, (CodedInputStream)codedInputStream, (ExtensionRegistryLite)extensionRegistryLite);
        }

        public final a newBuilderForType() {
            return ParamValue.newBuilder();
        }

        public static a newBuilder() {
            return DEFAULT_INSTANCE.toBuilder();
        }

        public static a newBuilder(ParamValue paramValue) {
            return DEFAULT_INSTANCE.toBuilder().a(paramValue);
        }

        public final a toBuilder() {
            if (this == DEFAULT_INSTANCE) {
                return new a(0);
            }
            return new a(0).a(this);
        }

        protected final a newBuilderForType(GeneratedMessageV3.BuilderParent object) {
            object = new a((GeneratedMessageV3.BuilderParent)object, 0);
            return object;
        }

        public static ParamValue getDefaultInstance() {
            return DEFAULT_INSTANCE;
        }

        public static Parser<ParamValue> parser() {
            return PARSER;
        }

        public final Parser<ParamValue> getParserForType() {
            return PARSER;
        }

        public final ParamValue getDefaultInstanceForType() {
            return DEFAULT_INSTANCE;
        }

        /* synthetic */ ParamValue(GeneratedMessageV3.Builder builder, com.huawei.hosscrcpy.protocol.a a2) {
            this(builder);
        }

        /* synthetic */ ParamValue(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite, com.huawei.hosscrcpy.protocol.a a2) {
            this(codedInputStream, extensionRegistryLite);
        }

        public static final class a
        extends GeneratedMessageV3.Builder<a>
        implements com.huawei.hosscrcpy.protocol.Scrcpy$b {
            private int a = 0;
            private Object b;

            private static Descriptors.Descriptor a() {
                return e;
            }

            protected final GeneratedMessageV3.FieldAccessorTable internalGetFieldAccessorTable() {
                return f.ensureFieldAccessorsInitialized(ParamValue.class, a.class);
            }

            private a() {
                alwaysUseFieldBuilders;
            }

            private a(GeneratedMessageV3.BuilderParent builderParent) {
                super(builderParent);
                alwaysUseFieldBuilders;
            }

            private static void b() {
                alwaysUseFieldBuilders;
            }

            private a c() {
                super.clear();
                this.a = 0;
                this.b = null;
                return this;
            }

            public final Descriptors.Descriptor getDescriptorForType() {
                return e;
            }

            private static ParamValue d() {
                return ParamValue.getDefaultInstance();
            }

            private ParamValue e() {
                ParamValue paramValue = this.f();
                if (!paramValue.isInitialized()) {
                    throw com.huawei.hosscrcpy.protocol.Scrcpy$ParamValue$a.newUninitializedMessageException((Message)paramValue);
                }
                return paramValue;
            }

            private ParamValue f() {
                ParamValue paramValue = new ParamValue(this, null);
                if (this.a == 1) {
                    paramValue.values_ = this.b;
                }
                if (this.a == 2) {
                    paramValue.values_ = this.b;
                }
                if (this.a == 3) {
                    paramValue.values_ = this.b;
                }
                if (this.a == 4) {
                    paramValue.values_ = this.b;
                }
                if (this.a == 5) {
                    paramValue.values_ = this.b;
                }
                if (this.a == 6) {
                    paramValue.values_ = this.b;
                }
                paramValue.valuesCase_ = this.a;
                this.onBuilt();
                return paramValue;
            }

            private a g() {
                return (a)super.clone();
            }

            private a a(Descriptors.FieldDescriptor fieldDescriptor, Object object) {
                return (a)super.setField(fieldDescriptor, object);
            }

            private a a(Descriptors.FieldDescriptor fieldDescriptor) {
                return (a)super.clearField(fieldDescriptor);
            }

            private a a(Descriptors.OneofDescriptor oneofDescriptor) {
                return (a)super.clearOneof(oneofDescriptor);
            }

            private a a(Descriptors.FieldDescriptor fieldDescriptor, int n2, Object object) {
                return (a)super.setRepeatedField(fieldDescriptor, n2, object);
            }

            private a b(Descriptors.FieldDescriptor fieldDescriptor, Object object) {
                return (a)super.addRepeatedField(fieldDescriptor, object);
            }

            private a a(Message message) {
                if (message instanceof ParamValue) {
                    return this.a((ParamValue)message);
                }
                super.mergeFrom(message);
                return this;
            }

            public final a a(ParamValue paramValue) {
                if (paramValue == ParamValue.getDefaultInstance()) {
                    return this;
                }
                switch (com.huawei.hosscrcpy.protocol.a.a[paramValue.getValuesCase().ordinal()]) {
                    case 1: {
                        this.a(paramValue.getValInt());
                        break;
                    }
                    case 2: {
                        this.a(paramValue.getValDouble());
                        break;
                    }
                    case 3: {
                        this.a = 3;
                        this.b = paramValue.values_;
                        this.onChanged();
                        break;
                    }
                    case 4: {
                        this.a(paramValue.getValBool());
                        break;
                    }
                    case 5: {
                        this.b(paramValue.getValBytes());
                        break;
                    }
                    case 6: {
                        this.a(paramValue.getValFloat());
                    }
                }
                this.b(paramValue.unknownFields);
                this.onChanged();
                return this;
            }

            public final boolean isInitialized() {
                return true;
            }

            private a a(CodedInputStream object, ExtensionRegistryLite extensionRegistryLite) {
                ParamValue paramValue = null;
                try {
                    paramValue = (ParamValue)PARSER.parsePartialFrom(object, extensionRegistryLite);
                }
                catch (InvalidProtocolBufferException invalidProtocolBufferException) {
                    object = invalidProtocolBufferException;
                    paramValue = (ParamValue)invalidProtocolBufferException.getUnfinishedMessage();
                    throw object.unwrapIOException();
                }
                finally {
                    if (paramValue != null) {
                        this.a(paramValue);
                    }
                }
                return this;
            }

            @Override
            public final b getValuesCase() {
                return com.huawei.hosscrcpy.protocol.Scrcpy$ParamValue$b.a(this.a);
            }

            private a h() {
                this.a = 0;
                this.b = null;
                this.onChanged();
                return this;
            }

            @Override
            public final long getValInt() {
                if (this.a == 1) {
                    return (Long)this.b;
                }
                return 0L;
            }

            private a a(long l2) {
                this.a = 1;
                this.b = l2;
                this.onChanged();
                return this;
            }

            private a i() {
                if (this.a == 1) {
                    this.a = 0;
                    this.b = null;
                    this.onChanged();
                }
                return this;
            }

            @Override
            public final double getValDouble() {
                if (this.a == 2) {
                    return (Double)this.b;
                }
                return 0.0;
            }

            private a a(double d2) {
                this.a = 2;
                this.b = d2;
                this.onChanged();
                return this;
            }

            private a j() {
                if (this.a == 2) {
                    this.a = 0;
                    this.b = null;
                    this.onChanged();
                }
                return this;
            }

            @Override
            public final String getValString() {
                Object object = "";
                if (this.a == 3) {
                    object = this.b;
                }
                if (!(object instanceof String)) {
                    object = (ByteString)object;
                    object = object.toStringUtf8();
                    if (this.a == 3) {
                        this.b = object;
                    }
                    return object;
                }
                return (String)object;
            }

            @Override
            public final ByteString getValStringBytes() {
                Object object = "";
                if (this.a == 3) {
                    object = this.b;
                }
                if (object instanceof String) {
                    object = ByteString.copyFromUtf8((String)((String)object));
                    if (this.a == 3) {
                        this.b = object;
                    }
                    return object;
                }
                return (ByteString)object;
            }

            private a a(String string) {
                if (string == null) {
                    throw new NullPointerException();
                }
                this.a = 3;
                this.b = string;
                this.onChanged();
                return this;
            }

            private a k() {
                if (this.a == 3) {
                    this.a = 0;
                    this.b = null;
                    this.onChanged();
                }
                return this;
            }

            private a a(ByteString byteString) {
                if (byteString == null) {
                    throw new NullPointerException();
                }
                ParamValue.checkByteStringIsUtf8((ByteString)byteString);
                this.a = 3;
                this.b = byteString;
                this.onChanged();
                return this;
            }

            @Override
            public final boolean getValBool() {
                if (this.a == 4) {
                    return (Boolean)this.b;
                }
                return false;
            }

            private a a(boolean bl) {
                this.a = 4;
                this.b = bl;
                this.onChanged();
                return this;
            }

            private a l() {
                if (this.a == 4) {
                    this.a = 0;
                    this.b = null;
                    this.onChanged();
                }
                return this;
            }

            @Override
            public final ByteString getValBytes() {
                if (this.a == 5) {
                    return (ByteString)this.b;
                }
                return ByteString.EMPTY;
            }

            private a b(ByteString byteString) {
                if (byteString == null) {
                    throw new NullPointerException();
                }
                this.a = 5;
                this.b = byteString;
                this.onChanged();
                return this;
            }

            private a m() {
                if (this.a == 5) {
                    this.a = 0;
                    this.b = null;
                    this.onChanged();
                }
                return this;
            }

            @Override
            public final float getValFloat() {
                if (this.a == 6) {
                    return ((Float)this.b).floatValue();
                }
                return 0.0f;
            }

            private a a(float f2) {
                this.a = 6;
                this.b = Float.valueOf(f2);
                this.onChanged();
                return this;
            }

            private a n() {
                if (this.a == 6) {
                    this.a = 0;
                    this.b = null;
                    this.onChanged();
                }
                return this;
            }

            private a a(UnknownFieldSet unknownFieldSet) {
                return (a)super.setUnknownFields(unknownFieldSet);
            }

            private a b(UnknownFieldSet unknownFieldSet) {
                return (a)super.mergeUnknownFields(unknownFieldSet);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder mergeUnknownFields(UnknownFieldSet unknownFieldSet) {
                return this.b(unknownFieldSet);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder setUnknownFields(UnknownFieldSet unknownFieldSet) {
                return this.a(unknownFieldSet);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder addRepeatedField(Descriptors.FieldDescriptor fieldDescriptor, Object object) {
                return this.b(fieldDescriptor, object);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder setRepeatedField(Descriptors.FieldDescriptor fieldDescriptor, int n2, Object object) {
                return this.a(fieldDescriptor, n2, object);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder clearOneof(Descriptors.OneofDescriptor oneofDescriptor) {
                return this.a(oneofDescriptor);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder clearField(Descriptors.FieldDescriptor fieldDescriptor) {
                return this.a(fieldDescriptor);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder setField(Descriptors.FieldDescriptor fieldDescriptor, Object object) {
                return this.a(fieldDescriptor, object);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder clear() {
                return this.c();
            }

            public final /* synthetic */ AbstractMessage.Builder mergeUnknownFields(UnknownFieldSet unknownFieldSet) {
                return this.b(unknownFieldSet);
            }

            public final /* synthetic */ AbstractMessage.Builder mergeFrom(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite) {
                return this.a(codedInputStream, extensionRegistryLite);
            }

            public final /* synthetic */ AbstractMessage.Builder mergeFrom(Message message) {
                return this.a(message);
            }

            public final /* synthetic */ AbstractMessage.Builder clear() {
                return this.c();
            }

            public final /* synthetic */ AbstractMessage.Builder clearOneof(Descriptors.OneofDescriptor oneofDescriptor) {
                return this.a(oneofDescriptor);
            }

            public final /* synthetic */ Message.Builder mergeUnknownFields(UnknownFieldSet unknownFieldSet) {
                return this.b(unknownFieldSet);
            }

            public final /* synthetic */ Message.Builder setUnknownFields(UnknownFieldSet unknownFieldSet) {
                return this.a(unknownFieldSet);
            }

            public final /* synthetic */ Message.Builder addRepeatedField(Descriptors.FieldDescriptor fieldDescriptor, Object object) {
                return this.b(fieldDescriptor, object);
            }

            public final /* synthetic */ Message.Builder setRepeatedField(Descriptors.FieldDescriptor fieldDescriptor, int n2, Object object) {
                return this.a(fieldDescriptor, n2, object);
            }

            public final /* synthetic */ Message.Builder clearOneof(Descriptors.OneofDescriptor oneofDescriptor) {
                return this.a(oneofDescriptor);
            }

            public final /* synthetic */ Message.Builder clearField(Descriptors.FieldDescriptor fieldDescriptor) {
                return this.a(fieldDescriptor);
            }

            public final /* synthetic */ Message.Builder setField(Descriptors.FieldDescriptor fieldDescriptor, Object object) {
                return this.a(fieldDescriptor, object);
            }

            public final /* synthetic */ Message.Builder mergeFrom(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite) {
                return this.a(codedInputStream, extensionRegistryLite);
            }

            public final /* synthetic */ Message buildPartial() {
                return this.f();
            }

            public final /* synthetic */ Message build() {
                return this.e();
            }

            public final /* synthetic */ Message.Builder mergeFrom(Message message) {
                return this.a(message);
            }

            public final /* synthetic */ Message.Builder clear() {
                return this.c();
            }

            public final /* synthetic */ MessageLite.Builder mergeFrom(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite) {
                return this.a(codedInputStream, extensionRegistryLite);
            }

            public final /* synthetic */ MessageLite buildPartial() {
                return this.f();
            }

            public final /* synthetic */ MessageLite build() {
                return this.e();
            }

            public final /* synthetic */ MessageLite.Builder clear() {
                return this.c();
            }

            public final /* synthetic */ MessageLite getDefaultInstanceForType() {
                return ParamValue.getDefaultInstance();
            }

            public final /* synthetic */ Message getDefaultInstanceForType() {
                return ParamValue.getDefaultInstance();
            }

            public final /* synthetic */ AbstractMessageLite.Builder mergeFrom(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite) {
                return this.a(codedInputStream, extensionRegistryLite);
            }

            /* synthetic */ a(byte by) {
                this();
            }

            /* synthetic */ a(GeneratedMessageV3.BuilderParent builderParent, byte by) {
                this(builderParent);
            }
        }

        public static final class b
        extends Enum<b>
        implements AbstractMessageLite.InternalOneOfEnum,
        Internal.EnumLite {
            public static final /* enum */ b a = new b(1);
            public static final /* enum */ b b = new b(2);
            public static final /* enum */ b c = new b(3);
            public static final /* enum */ b d = new b(4);
            public static final /* enum */ b e = new b(5);
            public static final /* enum */ b f = new b(6);
            public static final /* enum */ b g = new b(0);
            private final int h;
            private static final /* synthetic */ b[] i;

            public static b[] a() {
                return (b[])i.clone();
            }

            private static b a(String string) {
                return Enum.valueOf(b.class, string);
            }

            private b(int n3) {
                this.h = n3;
            }

            @Deprecated
            private static b b(int n2) {
                return com.huawei.hosscrcpy.protocol.Scrcpy$ParamValue$b.a(n2);
            }

            public static b a(int n2) {
                switch (n2) {
                    case 1: {
                        return a;
                    }
                    case 2: {
                        return b;
                    }
                    case 3: {
                        return c;
                    }
                    case 4: {
                        return d;
                    }
                    case 5: {
                        return e;
                    }
                    case 6: {
                        return f;
                    }
                    case 0: {
                        return g;
                    }
                }
                return null;
            }

            public final int getNumber() {
                return this.h;
            }

            static {
                i = new b[]{a, b, c, d, e, f, g};
            }
        }
    }

    public static interface b
    extends MessageOrBuilder {
        public long getValInt();

        public double getValDouble();

        public String getValString();

        public ByteString getValStringBytes();

        public boolean getValBool();

        public ByteString getValBytes();

        public float getValFloat();

        public ParamValue.b getValuesCase();
    }

    public static final class ReplyMessage
    extends GeneratedMessageV3
    implements d {
        private static final long serialVersionUID = 0L;
        public static final int DATA_FIELD_NUMBER = 1;
        private volatile Object data_;
        public static final int REPLY_TYPE_FIELD_NUMBER = 2;
        private int replyType_;
        public static final int PAYLOAD_FIELD_NUMBER = 3;
        private MapField<String, ParamValue> payload_;
        private byte memoizedIsInitialized = (byte)-1;
        private static final ReplyMessage DEFAULT_INSTANCE = new ReplyMessage();
        private static final Parser<ReplyMessage> PARSER = new e();

        private ReplyMessage(GeneratedMessageV3.Builder<?> builder) {
            super(builder);
        }

        private ReplyMessage() {
            this.data_ = "";
        }

        protected final Object newInstance(GeneratedMessageV3.UnusedPrivateParameter unusedPrivateParameter) {
            return new ReplyMessage();
        }

        public final UnknownFieldSet getUnknownFields() {
            return this.unknownFields;
        }

        private ReplyMessage(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite) {
            this();
            if (extensionRegistryLite == null) {
                throw new NullPointerException();
            }
            boolean bl = false;
            UnknownFieldSet.Builder builder = UnknownFieldSet.newBuilder();
            try {
                boolean bl2 = false;
                block12: while (!bl2) {
                    int n2 = codedInputStream.readTag();
                    switch (n2) {
                        case 0: {
                            bl2 = true;
                            continue block12;
                        }
                        case 10: {
                            String string = codedInputStream.readStringRequireUtf8();
                            this.data_ = string;
                            continue block12;
                        }
                        case 16: {
                            this.replyType_ = codedInputStream.readInt32();
                            continue block12;
                        }
                        case 26: {
                            if (!(bl & true)) {
                                this.payload_ = MapField.newMapField(b.a);
                                bl |= true;
                            }
                            MapEntry mapEntry = (MapEntry)codedInputStream.readMessage(b.a.getParserForType(), extensionRegistryLite);
                            this.payload_.getMutableMap().put(mapEntry.getKey(), mapEntry.getValue());
                            continue block12;
                        }
                    }
                    if (this.parseUnknownField(codedInputStream, builder, extensionRegistryLite, n2)) continue;
                    bl2 = true;
                }
                return;
            }
            catch (InvalidProtocolBufferException invalidProtocolBufferException) {
                InvalidProtocolBufferException invalidProtocolBufferException2 = invalidProtocolBufferException;
                throw invalidProtocolBufferException.setUnfinishedMessage((MessageLite)this);
            }
            catch (IOException iOException) {
                throw new InvalidProtocolBufferException(iOException).setUnfinishedMessage((MessageLite)this);
            }
            finally {
                this.unknownFields = builder.build();
                this.makeExtensionsImmutable();
            }
        }

        public static final Descriptors.Descriptor getDescriptor() {
            return a;
        }

        protected final MapField internalGetMapField(int n2) {
            switch (n2) {
                case 3: {
                    return this.internalGetPayload();
                }
            }
            throw new RuntimeException("Invalid map field number: " + n2);
        }

        protected final GeneratedMessageV3.FieldAccessorTable internalGetFieldAccessorTable() {
            return b.ensureFieldAccessorsInitialized(ReplyMessage.class, a.class);
        }

        @Override
        public final String getData() {
            Object object = this.data_;
            if (object instanceof String) {
                return (String)object;
            }
            object = (ByteString)object;
            this.data_ = object = object.toStringUtf8();
            return object;
        }

        @Override
        public final ByteString getDataBytes() {
            Object object = this.data_;
            if (object instanceof String) {
                this.data_ = object = ByteString.copyFromUtf8((String)((String)object));
                return object;
            }
            return (ByteString)object;
        }

        @Override
        public final int getReplyType() {
            return this.replyType_;
        }

        private MapField<String, ParamValue> internalGetPayload() {
            if (this.payload_ == null) {
                return MapField.emptyMapField(b.a);
            }
            return this.payload_;
        }

        @Override
        public final int getPayloadCount() {
            return this.internalGetPayload().getMap().size();
        }

        @Override
        public final boolean containsPayload(String string) {
            if (string == null) {
                throw new NullPointerException();
            }
            return this.internalGetPayload().getMap().containsKey(string);
        }

        @Override
        @Deprecated
        public final Map<String, ParamValue> getPayload() {
            return this.getPayloadMap();
        }

        @Override
        public final Map<String, ParamValue> getPayloadMap() {
            return this.internalGetPayload().getMap();
        }

        @Override
        public final ParamValue getPayloadOrDefault(String string, ParamValue paramValue) {
            if (string == null) {
                throw new NullPointerException();
            }
            Map map = this.internalGetPayload().getMap();
            if (map.containsKey(string)) {
                return (ParamValue)map.get(string);
            }
            return paramValue;
        }

        @Override
        public final ParamValue getPayloadOrThrow(String string) {
            if (string == null) {
                throw new NullPointerException();
            }
            Map map = this.internalGetPayload().getMap();
            if (!map.containsKey(string)) {
                throw new IllegalArgumentException();
            }
            return (ParamValue)map.get(string);
        }

        public final boolean isInitialized() {
            byte by = this.memoizedIsInitialized;
            if (by == 1) {
                return true;
            }
            if (by == 0) {
                return false;
            }
            this.memoizedIsInitialized = 1;
            return true;
        }

        public final void writeTo(CodedOutputStream codedOutputStream) {
            if (!this.getDataBytes().isEmpty()) {
                GeneratedMessageV3.writeString((CodedOutputStream)codedOutputStream, (int)1, (Object)this.data_);
            }
            if (this.replyType_ != 0) {
                codedOutputStream.writeInt32(2, this.replyType_);
            }
            GeneratedMessageV3.serializeStringMapTo((CodedOutputStream)codedOutputStream, this.internalGetPayload(), b.a, (int)3);
            this.unknownFields.writeTo(codedOutputStream);
        }

        public final int getSerializedSize() {
            int n2 = ((AbstractMessage)this).memoizedSize;
            if (n2 != -1) {
                return n2;
            }
            n2 = 0;
            if (!this.getDataBytes().isEmpty()) {
                n2 = 0 + GeneratedMessageV3.computeStringSize((int)1, (Object)this.data_);
            }
            if (this.replyType_ != 0) {
                n2 += CodedOutputStream.computeInt32Size((int)2, (int)this.replyType_);
            }
            for (Map.Entry entry : this.internalGetPayload().getMap().entrySet()) {
                MapEntry mapEntry = b.a.newBuilderForType().setKey(entry.getKey()).setValue(entry.getValue()).build();
                n2 += CodedOutputStream.computeMessageSize((int)3, (MessageLite)mapEntry);
            }
            ((AbstractMessage)this).memoizedSize = n2 += this.unknownFields.getSerializedSize();
            return n2;
        }

        public final boolean equals(Object object) {
            if (object == this) {
                return true;
            }
            if (!(object instanceof ReplyMessage)) {
                return super.equals(object);
            }
            object = (ReplyMessage)object;
            if (!this.getData().equals(((ReplyMessage)object).getData())) {
                return false;
            }
            if (this.getReplyType() != ((ReplyMessage)object).getReplyType()) {
                return false;
            }
            if (!this.internalGetPayload().equals(super.internalGetPayload())) {
                return false;
            }
            return this.unknownFields.equals((Object)((GeneratedMessageV3)object).unknownFields);
        }

        public final int hashCode() {
            if (((AbstractMessageLite)this).memoizedHashCode != 0) {
                return ((AbstractMessageLite)this).memoizedHashCode;
            }
            int n2 = 779 + ReplyMessage.getDescriptor().hashCode();
            n2 = n2 * 37 + 1;
            n2 = n2 * 53 + this.getData().hashCode();
            n2 = n2 * 37 + 2;
            n2 = n2 * 53 + this.getReplyType();
            if (!this.internalGetPayload().getMap().isEmpty()) {
                n2 = n2 * 37 + 3;
                n2 = n2 * 53 + this.internalGetPayload().hashCode();
            }
            ((AbstractMessageLite)this).memoizedHashCode = n2 = n2 * 29 + this.unknownFields.hashCode();
            return n2;
        }

        public static ReplyMessage parseFrom(ByteBuffer byteBuffer) {
            return (ReplyMessage)PARSER.parseFrom(byteBuffer);
        }

        public static ReplyMessage parseFrom(ByteBuffer byteBuffer, ExtensionRegistryLite extensionRegistryLite) {
            return (ReplyMessage)PARSER.parseFrom(byteBuffer, extensionRegistryLite);
        }

        public static ReplyMessage parseFrom(ByteString byteString) {
            return (ReplyMessage)PARSER.parseFrom(byteString);
        }

        public static ReplyMessage parseFrom(ByteString byteString, ExtensionRegistryLite extensionRegistryLite) {
            return (ReplyMessage)PARSER.parseFrom(byteString, extensionRegistryLite);
        }

        public static ReplyMessage parseFrom(byte[] byArray) {
            return (ReplyMessage)PARSER.parseFrom(byArray);
        }

        public static ReplyMessage parseFrom(byte[] byArray, ExtensionRegistryLite extensionRegistryLite) {
            return (ReplyMessage)PARSER.parseFrom(byArray, extensionRegistryLite);
        }

        public static ReplyMessage parseFrom(InputStream inputStream) {
            return (ReplyMessage)GeneratedMessageV3.parseWithIOException(PARSER, (InputStream)inputStream);
        }

        public static ReplyMessage parseFrom(InputStream inputStream, ExtensionRegistryLite extensionRegistryLite) {
            return (ReplyMessage)GeneratedMessageV3.parseWithIOException(PARSER, (InputStream)inputStream, (ExtensionRegistryLite)extensionRegistryLite);
        }

        public static ReplyMessage parseDelimitedFrom(InputStream inputStream) {
            return (ReplyMessage)GeneratedMessageV3.parseDelimitedWithIOException(PARSER, (InputStream)inputStream);
        }

        public static ReplyMessage parseDelimitedFrom(InputStream inputStream, ExtensionRegistryLite extensionRegistryLite) {
            return (ReplyMessage)GeneratedMessageV3.parseDelimitedWithIOException(PARSER, (InputStream)inputStream, (ExtensionRegistryLite)extensionRegistryLite);
        }

        public static ReplyMessage parseFrom(CodedInputStream codedInputStream) {
            return (ReplyMessage)GeneratedMessageV3.parseWithIOException(PARSER, (CodedInputStream)codedInputStream);
        }

        public static ReplyMessage parseFrom(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite) {
            return (ReplyMessage)GeneratedMessageV3.parseWithIOException(PARSER, (CodedInputStream)codedInputStream, (ExtensionRegistryLite)extensionRegistryLite);
        }

        public final a newBuilderForType() {
            return ReplyMessage.newBuilder();
        }

        public static a newBuilder() {
            return DEFAULT_INSTANCE.toBuilder();
        }

        public static a newBuilder(ReplyMessage replyMessage) {
            return DEFAULT_INSTANCE.toBuilder().a(replyMessage);
        }

        public final a toBuilder() {
            if (this == DEFAULT_INSTANCE) {
                return new a(0);
            }
            return new a(0).a(this);
        }

        protected final a newBuilderForType(GeneratedMessageV3.BuilderParent object) {
            object = new a((GeneratedMessageV3.BuilderParent)object, 0);
            return object;
        }

        public static ReplyMessage getDefaultInstance() {
            return DEFAULT_INSTANCE;
        }

        public static Parser<ReplyMessage> parser() {
            return PARSER;
        }

        public final Parser<ReplyMessage> getParserForType() {
            return PARSER;
        }

        public final ReplyMessage getDefaultInstanceForType() {
            return DEFAULT_INSTANCE;
        }

        /* synthetic */ ReplyMessage(GeneratedMessageV3.Builder builder, com.huawei.hosscrcpy.protocol.a a2) {
            this(builder);
        }

        /* synthetic */ ReplyMessage(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite, com.huawei.hosscrcpy.protocol.a a2) {
            this(codedInputStream, extensionRegistryLite);
        }

        public static final class a
        extends GeneratedMessageV3.Builder<a>
        implements d {
            private int a;
            private Object b = "";
            private int c;
            private MapField<String, ParamValue> d;

            private static Descriptors.Descriptor a() {
                return a;
            }

            protected final MapField internalGetMapField(int n2) {
                switch (n2) {
                    case 3: {
                        return this.j();
                    }
                }
                throw new RuntimeException("Invalid map field number: " + n2);
            }

            protected final MapField internalGetMutableMapField(int n2) {
                switch (n2) {
                    case 3: {
                        return this.k();
                    }
                }
                throw new RuntimeException("Invalid map field number: " + n2);
            }

            protected final GeneratedMessageV3.FieldAccessorTable internalGetFieldAccessorTable() {
                return b.ensureFieldAccessorsInitialized(ReplyMessage.class, a.class);
            }

            private a() {
                alwaysUseFieldBuilders;
            }

            private a(GeneratedMessageV3.BuilderParent builderParent) {
                super(builderParent);
                alwaysUseFieldBuilders;
            }

            private static void b() {
                alwaysUseFieldBuilders;
            }

            private a c() {
                super.clear();
                this.b = "";
                this.c = 0;
                this.k().clear();
                return this;
            }

            public final Descriptors.Descriptor getDescriptorForType() {
                return a;
            }

            private static ReplyMessage d() {
                return ReplyMessage.getDefaultInstance();
            }

            private ReplyMessage e() {
                ReplyMessage replyMessage = this.f();
                if (!replyMessage.isInitialized()) {
                    throw com.huawei.hosscrcpy.protocol.Scrcpy$ReplyMessage$a.newUninitializedMessageException((Message)replyMessage);
                }
                return replyMessage;
            }

            private ReplyMessage f() {
                ReplyMessage replyMessage = new ReplyMessage(this, null);
                replyMessage.data_ = this.b;
                replyMessage.replyType_ = this.c;
                replyMessage.payload_ = this.j();
                replyMessage.payload_.makeImmutable();
                this.onBuilt();
                return replyMessage;
            }

            private a g() {
                return (a)super.clone();
            }

            private a a(Descriptors.FieldDescriptor fieldDescriptor, Object object) {
                return (a)super.setField(fieldDescriptor, object);
            }

            private a a(Descriptors.FieldDescriptor fieldDescriptor) {
                return (a)super.clearField(fieldDescriptor);
            }

            private a a(Descriptors.OneofDescriptor oneofDescriptor) {
                return (a)super.clearOneof(oneofDescriptor);
            }

            private a a(Descriptors.FieldDescriptor fieldDescriptor, int n2, Object object) {
                return (a)super.setRepeatedField(fieldDescriptor, n2, object);
            }

            private a b(Descriptors.FieldDescriptor fieldDescriptor, Object object) {
                return (a)super.addRepeatedField(fieldDescriptor, object);
            }

            private a a(Message message) {
                if (message instanceof ReplyMessage) {
                    return this.a((ReplyMessage)message);
                }
                super.mergeFrom(message);
                return this;
            }

            public final a a(ReplyMessage replyMessage) {
                if (replyMessage == ReplyMessage.getDefaultInstance()) {
                    return this;
                }
                if (!replyMessage.getData().isEmpty()) {
                    this.b = replyMessage.data_;
                    this.onChanged();
                }
                if (replyMessage.getReplyType() != 0) {
                    this.a(replyMessage.getReplyType());
                }
                this.k().mergeFrom(replyMessage.internalGetPayload());
                this.b(replyMessage.unknownFields);
                this.onChanged();
                return this;
            }

            public final boolean isInitialized() {
                return true;
            }

            private a a(CodedInputStream object, ExtensionRegistryLite extensionRegistryLite) {
                ReplyMessage replyMessage = null;
                try {
                    replyMessage = (ReplyMessage)PARSER.parsePartialFrom(object, extensionRegistryLite);
                }
                catch (InvalidProtocolBufferException invalidProtocolBufferException) {
                    object = invalidProtocolBufferException;
                    replyMessage = (ReplyMessage)invalidProtocolBufferException.getUnfinishedMessage();
                    throw object.unwrapIOException();
                }
                finally {
                    if (replyMessage != null) {
                        this.a(replyMessage);
                    }
                }
                return this;
            }

            @Override
            public final String getData() {
                Object object = this.b;
                if (!(object instanceof String)) {
                    object = (ByteString)object;
                    this.b = object = object.toStringUtf8();
                    return object;
                }
                return (String)object;
            }

            @Override
            public final ByteString getDataBytes() {
                Object object = this.b;
                if (object instanceof String) {
                    this.b = object = ByteString.copyFromUtf8((String)((String)object));
                    return object;
                }
                return (ByteString)object;
            }

            private a a(String string) {
                if (string == null) {
                    throw new NullPointerException();
                }
                this.b = string;
                this.onChanged();
                return this;
            }

            private a h() {
                this.b = ReplyMessage.getDefaultInstance().getData();
                this.onChanged();
                return this;
            }

            private a a(ByteString byteString) {
                if (byteString == null) {
                    throw new NullPointerException();
                }
                ReplyMessage.checkByteStringIsUtf8((ByteString)byteString);
                this.b = byteString;
                this.onChanged();
                return this;
            }

            @Override
            public final int getReplyType() {
                return this.c;
            }

            private a a(int n2) {
                this.c = n2;
                this.onChanged();
                return this;
            }

            private a i() {
                this.c = 0;
                this.onChanged();
                return this;
            }

            private MapField<String, ParamValue> j() {
                if (this.d == null) {
                    return MapField.emptyMapField(com.huawei.hosscrcpy.protocol.Scrcpy$ReplyMessage$b.a);
                }
                return this.d;
            }

            private MapField<String, ParamValue> k() {
                this.onChanged();
                if (this.d == null) {
                    this.d = MapField.newMapField(com.huawei.hosscrcpy.protocol.Scrcpy$ReplyMessage$b.a);
                }
                if (!this.d.isMutable()) {
                    this.d = this.d.copy();
                }
                return this.d;
            }

            @Override
            public final int getPayloadCount() {
                return this.j().getMap().size();
            }

            @Override
            public final boolean containsPayload(String string) {
                if (string == null) {
                    throw new NullPointerException();
                }
                return this.j().getMap().containsKey(string);
            }

            @Override
            @Deprecated
            public final Map<String, ParamValue> getPayload() {
                return this.getPayloadMap();
            }

            @Override
            public final Map<String, ParamValue> getPayloadMap() {
                return this.j().getMap();
            }

            @Override
            public final ParamValue getPayloadOrDefault(String string, ParamValue paramValue) {
                if (string == null) {
                    throw new NullPointerException();
                }
                Map map = this.j().getMap();
                if (map.containsKey(string)) {
                    return (ParamValue)map.get(string);
                }
                return paramValue;
            }

            @Override
            public final ParamValue getPayloadOrThrow(String string) {
                if (string == null) {
                    throw new NullPointerException();
                }
                Map map = this.j().getMap();
                if (!map.containsKey(string)) {
                    throw new IllegalArgumentException();
                }
                return (ParamValue)map.get(string);
            }

            private a l() {
                this.k().getMutableMap().clear();
                return this;
            }

            private a b(String string) {
                if (string == null) {
                    throw new NullPointerException();
                }
                this.k().getMutableMap().remove(string);
                return this;
            }

            @Deprecated
            private Map<String, ParamValue> m() {
                return this.k().getMutableMap();
            }

            private a a(String string, ParamValue paramValue) {
                if (string == null) {
                    throw new NullPointerException();
                }
                if (paramValue == null) {
                    throw new NullPointerException();
                }
                this.k().getMutableMap().put(string, paramValue);
                return this;
            }

            private a a(Map<String, ParamValue> map) {
                this.k().getMutableMap().putAll(map);
                return this;
            }

            private a a(UnknownFieldSet unknownFieldSet) {
                return (a)super.setUnknownFields(unknownFieldSet);
            }

            private a b(UnknownFieldSet unknownFieldSet) {
                return (a)super.mergeUnknownFields(unknownFieldSet);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder mergeUnknownFields(UnknownFieldSet unknownFieldSet) {
                return this.b(unknownFieldSet);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder setUnknownFields(UnknownFieldSet unknownFieldSet) {
                return this.a(unknownFieldSet);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder addRepeatedField(Descriptors.FieldDescriptor fieldDescriptor, Object object) {
                return this.b(fieldDescriptor, object);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder setRepeatedField(Descriptors.FieldDescriptor fieldDescriptor, int n2, Object object) {
                return this.a(fieldDescriptor, n2, object);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder clearOneof(Descriptors.OneofDescriptor oneofDescriptor) {
                return this.a(oneofDescriptor);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder clearField(Descriptors.FieldDescriptor fieldDescriptor) {
                return this.a(fieldDescriptor);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder setField(Descriptors.FieldDescriptor fieldDescriptor, Object object) {
                return this.a(fieldDescriptor, object);
            }

            public final /* synthetic */ GeneratedMessageV3.Builder clear() {
                return this.c();
            }

            public final /* synthetic */ AbstractMessage.Builder mergeUnknownFields(UnknownFieldSet unknownFieldSet) {
                return this.b(unknownFieldSet);
            }

            public final /* synthetic */ AbstractMessage.Builder mergeFrom(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite) {
                return this.a(codedInputStream, extensionRegistryLite);
            }

            public final /* synthetic */ AbstractMessage.Builder mergeFrom(Message message) {
                return this.a(message);
            }

            public final /* synthetic */ AbstractMessage.Builder clear() {
                return this.c();
            }

            public final /* synthetic */ AbstractMessage.Builder clearOneof(Descriptors.OneofDescriptor oneofDescriptor) {
                return this.a(oneofDescriptor);
            }

            public final /* synthetic */ Message.Builder mergeUnknownFields(UnknownFieldSet unknownFieldSet) {
                return this.b(unknownFieldSet);
            }

            public final /* synthetic */ Message.Builder setUnknownFields(UnknownFieldSet unknownFieldSet) {
                return this.a(unknownFieldSet);
            }

            public final /* synthetic */ Message.Builder addRepeatedField(Descriptors.FieldDescriptor fieldDescriptor, Object object) {
                return this.b(fieldDescriptor, object);
            }

            public final /* synthetic */ Message.Builder setRepeatedField(Descriptors.FieldDescriptor fieldDescriptor, int n2, Object object) {
                return this.a(fieldDescriptor, n2, object);
            }

            public final /* synthetic */ Message.Builder clearOneof(Descriptors.OneofDescriptor oneofDescriptor) {
                return this.a(oneofDescriptor);
            }

            public final /* synthetic */ Message.Builder clearField(Descriptors.FieldDescriptor fieldDescriptor) {
                return this.a(fieldDescriptor);
            }

            public final /* synthetic */ Message.Builder setField(Descriptors.FieldDescriptor fieldDescriptor, Object object) {
                return this.a(fieldDescriptor, object);
            }

            public final /* synthetic */ Message.Builder mergeFrom(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite) {
                return this.a(codedInputStream, extensionRegistryLite);
            }

            public final /* synthetic */ Message buildPartial() {
                return this.f();
            }

            public final /* synthetic */ Message build() {
                return this.e();
            }

            public final /* synthetic */ Message.Builder mergeFrom(Message message) {
                return this.a(message);
            }

            public final /* synthetic */ Message.Builder clear() {
                return this.c();
            }

            public final /* synthetic */ MessageLite.Builder mergeFrom(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite) {
                return this.a(codedInputStream, extensionRegistryLite);
            }

            public final /* synthetic */ MessageLite buildPartial() {
                return this.f();
            }

            public final /* synthetic */ MessageLite build() {
                return this.e();
            }

            public final /* synthetic */ MessageLite.Builder clear() {
                return this.c();
            }

            public final /* synthetic */ MessageLite getDefaultInstanceForType() {
                return ReplyMessage.getDefaultInstance();
            }

            public final /* synthetic */ Message getDefaultInstanceForType() {
                return ReplyMessage.getDefaultInstance();
            }

            public final /* synthetic */ AbstractMessageLite.Builder mergeFrom(CodedInputStream codedInputStream, ExtensionRegistryLite extensionRegistryLite) {
                return this.a(codedInputStream, extensionRegistryLite);
            }

            /* synthetic */ a(byte by) {
                this();
            }

            /* synthetic */ a(GeneratedMessageV3.BuilderParent builderParent, byte by) {
                this(builderParent);
            }
        }

        private static final class b {
            static final MapEntry<String, ParamValue> a = MapEntry.newDefaultInstance((Descriptors.Descriptor)Scrcpy.d(), (WireFormat.FieldType)WireFormat.FieldType.STRING, (Object)"", (WireFormat.FieldType)WireFormat.FieldType.MESSAGE, (Object)ParamValue.getDefaultInstance());

            private b() {
            }
        }
    }

    public static interface d
    extends MessageOrBuilder {
        public String getData();

        public ByteString getDataBytes();

        public int getReplyType();

        public int getPayloadCount();

        public boolean containsPayload(String var1);

        @Deprecated
        public Map<String, ParamValue> getPayload();

        public Map<String, ParamValue> getPayloadMap();

        public ParamValue getPayloadOrDefault(String var1, ParamValue var2);

        public ParamValue getPayloadOrThrow(String var1);
    }
}

