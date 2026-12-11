package com.smarthomeco.tv;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.ActivityInfo;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.drawable.Drawable;
import android.os.Bundle;
import android.provider.Settings;
import android.util.Base64;
import android.view.KeyEvent;
import android.view.View;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * The Android side of the TV launcher. It does three things: registers as a home screen,
 * shows the bundled screens (tv/web/index.html) full screen, and gives those screens the
 * list of installed apps and a way to start one. Everything the user sees is in the web page.
 */
public class MainActivity extends Activity {
    private static final String PAGE = "file:///android_asset/index.html";
    private WebView web;
    private final Map<String, String> iconCache = new HashMap<>();

    @Override
    @SuppressLint({"SetJavaScriptEnabled", "AddJavascriptInterface"})
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        web = new WebView(this);
        web.setBackgroundColor(Color.BLACK);
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        web.setVerticalScrollBarEnabled(false);
        web.setHorizontalScrollBarEnabled(false);
        web.setOnLongClickListener(v -> true);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(true);
        // The page is loaded from the app's own files and talks to the hub on the home network.
        s.setAllowUniversalAccessFromFileURLs(true);
        s.setTextZoom(100);
        s.setMediaPlaybackRequiresUserGesture(false);   // advert videos start by themselves, muted
        // Only the bundled page may ever load here, because it can list and start apps.
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                return !request.getUrl().toString().startsWith("file:///android_asset/");
            }
        });
        web.addJavascriptInterface(new Bridge(), "SHCNative");
        setContentView(web);
        web.loadUrl(PAGE);
        web.requestFocus();
    }

    @Override
    protected void onResume() {
        super.onResume();
        hideSystemBars();
        js("window.tvResume&&tvResume()");
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (hasFocus) hideSystemBars();
    }

    /** Home pressed while the launcher is already showing: go back to the first screen. */
    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        if (intent != null && intent.hasCategory(Intent.CATEGORY_HOME)) js("window.tvHome&&tvHome()");
    }

    /** Back never leaves a home screen. The page decides what it closes. */
    @Override
    public boolean dispatchKeyEvent(KeyEvent event) {
        if (event.getKeyCode() == KeyEvent.KEYCODE_BACK) {
            if (event.getAction() == KeyEvent.ACTION_UP) js("window.tvBack&&tvBack()");
            return true;
        }
        return super.dispatchKeyEvent(event);
    }

    private void js(String code) {
        if (web != null) web.evaluateJavascript(code, null);
    }

    @SuppressWarnings("deprecation")
    private void hideSystemBars() {
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_FULLSCREEN
                | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                | View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
    }

    /** What the page may ask the TV for. Called from the page's JavaScript, off the main thread. */
    private class Bridge {
        /** Installed apps as JSON: [{p: package, l: name, tv: made for TV}], TV apps first. */
        @JavascriptInterface
        public String apps() {
            PackageManager pm = getPackageManager();
            Map<String, JSONObject> found = new LinkedHashMap<>();
            try {
                collect(pm, Intent.CATEGORY_LEANBACK_LAUNCHER, true, found);
                collect(pm, Intent.CATEGORY_LAUNCHER, false, found);
            } catch (Exception e) {
                return "[]";
            }
            return new JSONArray(found.values()).toString();
        }

        /** One app's picture as JSON: {b: true for a wide TV banner, d: PNG data URL}. */
        @JavascriptInterface
        public String icon(String pkg) {
            synchronized (iconCache) {
                String hit = iconCache.get(pkg);
                if (hit != null) return hit;
            }
            String out = "{}";
            try {
                PackageManager pm = getPackageManager();
                Drawable d = null;
                boolean banner = true;
                Intent tv = pm.getLeanbackLaunchIntentForPackage(pkg);
                if (tv != null && tv.getComponent() != null) d = pm.getActivityBanner(tv.getComponent());
                if (d == null) d = pm.getApplicationBanner(pkg);
                if (d == null) {
                    banner = false;
                    d = pm.getApplicationIcon(pkg);
                }
                int w = banner ? 480 : 192, h = banner ? 270 : 192;
                Bitmap bmp = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
                Canvas c = new Canvas(bmp);
                d.setBounds(0, 0, w, h);
                d.draw(c);
                ByteArrayOutputStream png = new ByteArrayOutputStream();
                bmp.compress(Bitmap.CompressFormat.PNG, 100, png);
                bmp.recycle();
                out = new JSONObject().put("b", banner)
                        .put("d", "data:image/png;base64," + Base64.encodeToString(png.toByteArray(), Base64.NO_WRAP))
                        .toString();
            } catch (Exception ignored) {
                // No picture: the page draws the app's first letter instead.
            }
            synchronized (iconCache) {
                iconCache.put(pkg, out);
            }
            return out;
        }

        @JavascriptInterface
        public void launch(String pkg) {
            runOnUiThread(() -> {
                try {
                    PackageManager pm = getPackageManager();
                    Intent i = pm.getLeanbackLaunchIntentForPackage(pkg);
                    if (i == null) i = pm.getLaunchIntentForPackage(pkg);
                    if (i == null) return;
                    i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                    startActivity(i);
                } catch (Exception ignored) {
                    // App was removed or cannot start: stay on the home screen.
                }
            });
        }

        /** Opens the TV's own settings (Wi-Fi, display, accounts). */
        @JavascriptInterface
        public void settings() {
            runOnUiThread(() -> {
                try {
                    startActivity(new Intent(Settings.ACTION_SETTINGS).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                } catch (Exception ignored) {
                    // Some TVs hide their settings from other apps.
                }
            });
        }

        @JavascriptInterface
        public String version() {
            try {
                return getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
            } catch (Exception e) {
                return "";
            }
        }
    }

    private void collect(PackageManager pm, String category, boolean tv, Map<String, JSONObject> into) throws Exception {
        Intent query = new Intent(Intent.ACTION_MAIN).addCategory(category);
        List<JSONObject> batch = new ArrayList<>();
        for (ResolveInfo r : pm.queryIntentActivities(query, 0)) {
            ActivityInfo a = r.activityInfo;
            if (a == null || a.packageName.equals(getPackageName()) || into.containsKey(a.packageName)) continue;
            JSONObject o = new JSONObject().put("p", a.packageName).put("l", String.valueOf(r.loadLabel(pm))).put("tv", tv);
            into.put(a.packageName, o);
            batch.add(o);
        }
        // Keep each group in name order. LinkedHashMap keeps insertion order, so re-insert sorted.
        Collections.sort(batch, (x, y) -> x.optString("l").compareToIgnoreCase(y.optString("l")));
        for (JSONObject o : batch) {
            into.remove(o.optString("p"));
        }
        for (JSONObject o : batch) {
            into.put(o.optString("p"), o);
        }
    }
}
