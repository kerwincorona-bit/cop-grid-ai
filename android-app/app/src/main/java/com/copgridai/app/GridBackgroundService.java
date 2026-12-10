package com.copgridai.app;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.Service;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Build;
import android.os.IBinder;
import org.json.JSONArray;
import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;

public class GridBackgroundService extends Service {
    private static final String CHANNEL_ID = "grid_ai_background";
    private static final int NOTIFICATION_ID = 7101;
    private static final String SYMBOL = "USDTCOP";
    private static final String PREFS = "grid_ai_local_analysis";
    private static final long INTERVAL_MINUTES = 5L;
    private ScheduledExecutorService executor;
    private NotificationManager notificationManager;

    @Override public void onCreate() {
        super.onCreate();
        notificationManager = getSystemService(NotificationManager.class);
        createNotificationChannel();
        startForeground(NOTIFICATION_ID, buildNotification("Preparando análisis local DEMO…"));
        executor = Executors.newSingleThreadScheduledExecutor();
    }

    @Override public int onStartCommand(Intent intent, int flags, int startId) {
        if (executor != null && !executor.isShutdown()) {
            executor.scheduleWithFixedDelay(this::analyzeSafely, 0L, INTERVAL_MINUTES, TimeUnit.MINUTES);
        }
        return START_STICKY;
    }

    private void analyzeSafely() {
        try {
            Analysis a = fetchAndAnalyze();
            String summary = String.format(Locale.US, "%s · último cierre: %.4f", a.regime, a.price);
            getSharedPreferences(PREFS, MODE_PRIVATE).edit()
                .putString("last_regime", a.regime)
                .putString("last_price", Double.toString(a.price))
                .putString("last_summary", summary)
                .putString("last_checked_utc_ms", Long.toString(System.currentTimeMillis()))
                .putBoolean("real_orders_enabled", false)
                .apply();
            updateNotification(summary);
        } catch (Exception e) {
            SharedPreferences p = getSharedPreferences(PREFS, MODE_PRIVATE);
            updateNotification("Sin datos de mercado. " +
                p.getString("last_summary", "Esperando primer análisis válido."));
        }
    }

    private Analysis fetchAndAnalyze() throws Exception {
        HttpURLConnection c = null;
        InputStream in = null;
        try {
            URL url = new URL("https://api.binance.com/api/v3/klines?symbol=" +
                SYMBOL + "&interval=1h&limit=100");
            c = (HttpURLConnection) url.openConnection();
            c.setRequestMethod("GET");
            c.setConnectTimeout(10000);
            c.setReadTimeout(10000);
            c.setUseCaches(false);
            c.setRequestProperty("Accept", "application/json");
            int status = c.getResponseCode();
            in = status >= 200 && status < 300 ? c.getInputStream() : c.getErrorStream();
            if (status < 200 || status >= 300) throw new IllegalStateException("Binance HTTP " + status);
            StringBuilder json = new StringBuilder();
            try (BufferedReader reader = new BufferedReader(new InputStreamReader(in, StandardCharsets.UTF_8))) {
                String line;
                while ((line = reader.readLine()) != null) json.append(line);
            }
            in = null;
            JSONArray rows = new JSONArray(json.toString());
            List<Double> closes = new ArrayList<>();
            long now = System.currentTimeMillis();
            for (int i = 0; i < rows.length(); i++) {
                JSONArray candle = rows.getJSONArray(i);
                if (candle.length() < 7 || candle.getLong(6) >= now) continue;
                double close = Double.parseDouble(candle.getString(4));
                if (!Double.isFinite(close) || close <= 0) throw new IllegalStateException("Cierre inválido");
                closes.add(close);
            }
            if (closes.size() < 21) throw new IllegalStateException("Menos de 21 velas cerradas");
            return classify(closes);
        } finally {
            if (in != null) try { in.close(); } catch (Exception ignored) {}
            if (c != null) c.disconnect();
        }
    }

    private Analysis classify(List<Double> closes) {
        double ema9 = ema(closes, 9);
        double ema21 = ema(closes, 21);
        int last = closes.size() - 1;
        double price = closes.get(last);
        double change = (price / closes.get(last - 5) - 1.0) * 100.0;
        double emaDiff = (ema9 / ema21 - 1.0) * 100.0;
        double volatility = 0.0;
        for (int i = closes.size() - 14; i < closes.size(); i++) {
            volatility += Math.abs((closes.get(i) / closes.get(i - 1) - 1.0) * 100.0);
        }
        volatility /= 14.0;
        double trend = Math.max(0.10, volatility * 0.75);
        double lateralEma = Math.max(0.10, volatility * 0.50);
        double lateralChange = Math.max(0.10, volatility);
        String regime;
        if (emaDiff >= trend && change >= trend) regime = "ALCISTA";
        else if (emaDiff <= -trend && change <= -trend) regime = "BAJISTA";
        else if (Math.abs(emaDiff) <= lateralEma && Math.abs(change) <= lateralChange) regime = "LATERAL";
        else regime = "TRANSICION";
        return new Analysis(regime, price);
    }

    private double ema(List<Double> values, int period) {
        double multiplier = 2.0 / (period + 1.0);
        double result = values.get(0);
        for (int i = 1; i < values.size(); i++) result += (values.get(i) - result) * multiplier;
        return result;
    }

    private void updateNotification(String status) {
        if (notificationManager != null) notificationManager.notify(NOTIFICATION_ID, buildNotification(status));
    }

    private void createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationChannel channel = new NotificationChannel(CHANNEL_ID,
                "GRID AI — análisis DEMO", NotificationManager.IMPORTANCE_LOW);
            channel.setDescription("Análisis local de datos públicos. Sin órdenes reales.");
            if (notificationManager != null) notificationManager.createNotificationChannel(channel);
        }
    }

    private Notification buildNotification(String status) {
        Notification.Builder b = Build.VERSION.SDK_INT >= Build.VERSION_CODES.O
            ? new Notification.Builder(this, CHANNEL_ID) : new Notification.Builder(this);
        return b.setSmallIcon(android.R.drawable.ic_popup_sync)
            .setContentTitle("GRID AI · análisis DEMO activo")
            .setContentText(status)
            .setStyle(new Notification.BigTextStyle().bigText(status +
                " · Solo lectura de Binance. No realiza compras ni ventas reales."))
            .setOngoing(true).setCategory(Notification.CATEGORY_SERVICE).build();
    }

    @Override public void onDestroy() {
        if (executor != null) executor.shutdownNow();
        super.onDestroy();
    }
    @Override public IBinder onBind(Intent intent) { return null; }

    private static final class Analysis {
        final String regime;
        final double price;
        Analysis(String regime, double price) { this.regime = regime; this.price = price; }
    }
}
