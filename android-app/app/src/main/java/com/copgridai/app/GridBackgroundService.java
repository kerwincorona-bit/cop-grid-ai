package com.copgridai.app;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.Service;
import android.content.Intent;
import android.os.Build;
import android.os.IBinder;

public class GridBackgroundService extends Service {
    private static final String CHANNEL_ID = "grid_ai_background";
    private static final int NOTIFICATION_ID = 7101;

    @Override
    public void onCreate() {
        super.onCreate();
        createNotificationChannel();
        startForeground(NOTIFICATION_ID, buildNotification());
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        // Foundation only: the local market-analysis engine is not connected yet.
        // No exchange orders, API keys, or trading actions are executed here.
        return START_STICKY;
    }

    private void createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationChannel channel = new NotificationChannel(
                CHANNEL_ID,
                "GRID AI — servicio DEMO",
                NotificationManager.IMPORTANCE_LOW
            );
            channel.setDescription("Indica que el servicio de segundo plano de GRID AI está activo.");
            NotificationManager manager = getSystemService(NotificationManager.class);
            if (manager != null) manager.createNotificationChannel(channel);
        }
    }

    private Notification buildNotification() {
        Notification.Builder builder = Build.VERSION.SDK_INT >= Build.VERSION_CODES.O
            ? new Notification.Builder(this, CHANNEL_ID)
            : new Notification.Builder(this);
        return builder
            .setSmallIcon(android.R.drawable.ic_popup_sync)
            .setContentTitle("GRID AI — servicio activo")
            .setContentText("Servicio DEMO activo. Motor de análisis local pendiente de integrar.")
            .setOngoing(true)
            .setCategory(Notification.CATEGORY_SERVICE)
            .build();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
