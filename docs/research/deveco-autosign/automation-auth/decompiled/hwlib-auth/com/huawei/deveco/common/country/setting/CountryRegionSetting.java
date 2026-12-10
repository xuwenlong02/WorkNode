/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.application.PathManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.project.ProjectManager
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.util.concurrency.AppExecutorUtil
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.deveco.common.country.setting;

import com.huawei.deveco.common.country.manager.CountryRegionManager;
import com.huawei.deveco.common.country.setting.CountryCodeListener;
import com.intellij.openapi.application.PathManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.project.ProjectManager;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.util.concurrency.AppExecutorUtil;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.io.OutputStreamWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.OpenOption;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.StandardOpenOption;
import java.nio.file.attribute.FileAttribute;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import javax.xml.parsers.DocumentBuilder;
import javax.xml.parsers.DocumentBuilderFactory;
import javax.xml.parsers.ParserConfigurationException;
import javax.xml.transform.Transformer;
import javax.xml.transform.TransformerConfigurationException;
import javax.xml.transform.TransformerException;
import javax.xml.transform.TransformerFactory;
import javax.xml.transform.dom.DOMSource;
import javax.xml.transform.stream.StreamResult;
import org.apache.commons.lang3.StringUtils;
import org.w3c.dom.Document;
import org.w3c.dom.Element;
import org.w3c.dom.NamedNodeMap;
import org.w3c.dom.Node;
import org.w3c.dom.NodeList;
import org.xml.sax.SAXException;

public class CountryRegionSetting {
    private static final Logger LOG = Logger.getInstance(CountryRegionSetting.class);
    private static final Path COUNTRY_PATH = Paths.get(PathManager.getOptionsPath(), "country.region.xml");
    private static final String ATTRIBUTE_CLASS_NAME = "name";
    private static final String ATTRIBUTE_APPLICATION_NAME = "application";
    private static final String ATTRIBUTE_COMPONENT_NAME = "component";
    private static final String ATTRIBUTE_COMPONENT_VALUE = "CountryRegionSetting";
    private static final String ELEMENT_COUNTRY = "countryregion";
    private static final String SAVE_COUNTRY_CODE = "PROJECT_MGMT-SAVE_COUNTRY_CODE";
    private static final String EMPTY = "";
    private static final Object LOCK = new Object();
    private static final ExecutorService SAVE_COUNTRY_CODE_EXECUTOR = AppExecutorUtil.createBoundedApplicationPoolExecutor((String)"PROJECT_MGMT-SAVE_COUNTRY_CODE", (int)1);
    private volatile String countryCode = "";

    private CountryRegionSetting() {
        if (Files.exists(COUNTRY_PATH, new LinkOption[0])) {
            this.countryCode = this.readCountryCode();
        }
    }

    public static CountryRegionSetting getInstance() {
        return CountryRegionSettingHolder.COUNTRY_REGION_SETTING;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public String getUserCountryRegion() {
        if (StringUtils.isEmpty((CharSequence)this.countryCode)) {
            Object object = LOCK;
            synchronized (object) {
                if (StringUtils.isEmpty((CharSequence)this.countryCode)) {
                    this.countryCode = CountryRegionManager.getDefaultRegion();
                    this.saveCountryCodeAsync(this.countryCode);
                }
            }
        }
        return this.countryCode;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public void setUserCountryRegion(String strCountry) {
        if (strCountry == null || strCountry.isEmpty()) {
            LOG.warn("can not set country code to an empty value");
            return;
        }
        Object object = LOCK;
        synchronized (object) {
            String oldCountryCode = this.countryCode;
            this.countryCode = strCountry;
            if (!this.countryCode.equals(oldCountryCode)) {
                this.notifyCountryCodeChange(this.countryCode);
            }
            this.saveCountryCodeAsync(strCountry);
            LOG.info(String.format(Locale.ENGLISH, "country code has been updated,the code is %s", this.countryCode));
        }
    }

    /*
     * Enabled aggressive block sorting
     * Enabled unnecessary exception pruning
     * Enabled aggressive exception aggregation
     */
    private String readCountryCode() {
        try (InputStream inputStream = Files.newInputStream(COUNTRY_PATH, new OpenOption[0]);){
            DocumentBuilder documentBuilder = this.createDocumentBuilder();
            Document document = documentBuilder.parse(inputStream);
            NodeList item = document.getElementsByTagName(ELEMENT_COUNTRY);
            if (item.getLength() == 0) {
                String string = EMPTY;
                return string;
            }
            NamedNodeMap map = item.item(0).getAttributes();
            Node node = map.getNamedItem(ATTRIBUTE_CLASS_NAME);
            if (node == null) {
                String string = EMPTY;
                return string;
            }
            String strCountry = node.getNodeValue();
            if (StringUtil.isEmpty((String)strCountry)) return EMPTY;
            String string = strCountry;
            return string;
        }
        catch (IOException | ParserConfigurationException | SAXException exception) {
            LOG.warn("Failed to read country xml. " + exception.getMessage());
            return EMPTY;
        }
        catch (Throwable throwable) {
            LOG.warn("Read country code failed due to: " + throwable.getMessage());
        }
        return EMPTY;
    }

    private void saveCountryCodeAsync(String region) {
        SAVE_COUNTRY_CODE_EXECUTOR.execute(() -> {
            try {
                this.ensureParent();
                Document document = this.createDocument(region);
                Transformer transformer = this.createTransformer();
                try (OutputStream outputStream = Files.newOutputStream(COUNTRY_PATH, StandardOpenOption.CREATE, StandardOpenOption.WRITE, StandardOpenOption.TRUNCATE_EXISTING);
                     OutputStreamWriter printWriter = new OutputStreamWriter(outputStream, StandardCharsets.UTF_8);){
                    StreamResult result = new StreamResult(printWriter);
                    transformer.transform(new DOMSource(document), result);
                }
            }
            catch (IOException | ParserConfigurationException | TransformerException | SAXException e) {
                LOG.warn("save country region failed. " + e.getMessage());
            }
        });
    }

    private void notifyCountryCodeChange(String newCountryCode) {
        Project[] openProjects;
        for (Project openProject : openProjects = ProjectManager.getInstance().getOpenProjects()) {
            ((CountryCodeListener)openProject.getMessageBus().syncPublisher(CountryCodeListener.TOPIC)).countryCodeChanged(newCountryCode);
        }
    }

    private void ensureParent() throws IOException {
        Path parent = COUNTRY_PATH.getParent();
        if (parent != null && !Files.exists(parent, new LinkOption[0])) {
            Files.createDirectories(parent, new FileAttribute[0]);
        }
    }

    private Transformer createTransformer() throws TransformerConfigurationException {
        TransformerFactory factory = TransformerFactory.newInstance();
        factory.setFeature("http://javax.xml.XMLConstants/feature/secure-processing", true);
        factory.setAttribute("http://javax.xml.XMLConstants/property/accessExternalDTD", EMPTY);
        factory.setAttribute("http://javax.xml.XMLConstants/property/accessExternalStylesheet", EMPTY);
        Transformer transformer = factory.newTransformer();
        transformer.setOutputProperty("omit-xml-declaration", "yes");
        transformer.setOutputProperty("indent", "yes");
        transformer.setOutputProperty("encoding", StandardCharsets.UTF_8.toString());
        return transformer;
    }

    private Document createDocument(String region) throws IOException, SAXException, ParserConfigurationException {
        DocumentBuilder builder = this.createDocumentBuilder();
        Document document = builder.newDocument();
        Element root = document.createElement(ATTRIBUTE_APPLICATION_NAME);
        document.appendChild(root);
        Element component = document.createElement(ATTRIBUTE_COMPONENT_NAME);
        component.setAttribute(ATTRIBUTE_CLASS_NAME, ATTRIBUTE_COMPONENT_VALUE);
        root.appendChild(component);
        Element countryRegion = document.createElement(ELEMENT_COUNTRY);
        countryRegion.setAttribute(ATTRIBUTE_CLASS_NAME, region);
        component.appendChild(countryRegion);
        return document;
    }

    private DocumentBuilder createDocumentBuilder() throws ParserConfigurationException, IOException, SAXException {
        DocumentBuilderFactory factory = DocumentBuilderFactory.newInstance();
        factory.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);
        factory.setFeature("http://xml.org/sax/features/external-general-entities", false);
        factory.setFeature("http://xml.org/sax/features/external-parameter-entities", false);
        factory.setFeature("http://javax.xml.XMLConstants/feature/secure-processing", true);
        factory.setValidating(true);
        factory.setExpandEntityReferences(false);
        return factory.newDocumentBuilder();
    }

    private static class CountryRegionSettingHolder {
        static final CountryRegionSetting COUNTRY_REGION_SETTING = new CountryRegionSetting();

        private CountryRegionSettingHolder() {
        }
    }
}

