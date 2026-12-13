#!/usr/bin/env node
/**
 * Configures the generated Capacitor Android project:
 * 1. Ensures INTERNET & ACCESS_NETWORK_STATE permissions in AndroidManifest.xml
 * 2. Configures light-mode status bar (#FFFFFF background, dark icons) in styles.xml & colors.xml
 * 3. Copies the custom Resume Matcher PNG icons into android/app/src/main/res/mipmap-*
 * 4. Sets adaptive launcher background color to crisp #FFFFFF
 */

import fs from 'node:fs';
import path from 'node:path';

const root = process.cwd();
const androidRes = path.join(root, 'android', 'app', 'src', 'main', 'res');
const manifestPath = path.join(root, 'android', 'app', 'src', 'main', 'AndroidManifest.xml');

if (!fs.existsSync(manifestPath)) {
  console.error('Error: android/ project not found. Run `npx cap add android` first.');
  process.exit(1);
}

// 1. Ensure INTERNET and ACCESS_NETWORK_STATE permissions in AndroidManifest.xml
let manifest = fs.readFileSync(manifestPath, 'utf8');
const requiredPermissions = [
  '<uses-permission android:name="android.permission.INTERNET" />',
  '<uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />'
];

for (const perm of requiredPermissions) {
  if (!manifest.includes(perm)) {
    manifest = manifest.replace('</manifest>', `    ${perm}\n</manifest>`);
  }
}
fs.writeFileSync(manifestPath, manifest, 'utf8');
console.log('✓ Verified AndroidManifest.xml permissions (INTERNET, ACCESS_NETWORK_STATE)');

// 2. Configure light-mode status bar (#FFFFFF + dark status bar icons) in values/colors.xml & styles.xml
const valuesDir = path.join(androidRes, 'values');
fs.mkdirSync(valuesDir, { recursive: true });

const colorsXml = `<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="colorPrimary">#FFFFFF</color>
    <color name="colorPrimaryDark">#FFFFFF</color>
    <color name="colorAccent">#2563EB</color>
    <color name="ic_launcher_background">#FFFFFF</color>
</resources>
`;
fs.writeFileSync(path.join(valuesDir, 'colors.xml'), colorsXml, 'utf8');

const stylesXml = `<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="AppTheme" parent="Theme.AppCompat.Light.DarkActionBar">
        <item name="colorPrimary">@color/colorPrimary</item>
        <item name="colorPrimaryDark">@color/colorPrimaryDark</item>
        <item name="colorAccent">@color/colorAccent</item>
        <item name="android:statusBarColor">#FFFFFF</item>
        <item name="android:windowLightStatusBar">true</item>
        <item name="android:navigationBarColor">#FFFFFF</item>
        <item name="android:windowBackground">#FFFFFF</item>
    </style>

    <style name="AppTheme.NoActionBar" parent="Theme.AppCompat.Light.NoActionBar">
        <item name="windowActionBar">false</item>
        <item name="windowNoTitle">true</item>
        <item name="android:background">@null</item>
        <item name="android:statusBarColor">#FFFFFF</item>
        <item name="android:windowLightStatusBar">true</item>
        <item name="android:navigationBarColor">#FFFFFF</item>
        <item name="android:windowBackground">#FFFFFF</item>
    </style>

    <style name="AppTheme.NoActionBarLaunch" parent="Theme.SplashScreen">
        <item name="android:background">#FFFFFF</item>
        <item name="android:statusBarColor">#FFFFFF</item>
        <item name="android:windowLightStatusBar">true</item>
    </style>
</resources>
`;
fs.writeFileSync(path.join(valuesDir, 'styles.xml'), stylesXml, 'utf8');
console.log('✓ Configured light-mode Android status bar (#FFFFFF, dark status icons)');

// 3. Copy custom Resume Matcher PNG icons into mipmap-* folders
const iconsSrcRoot = path.join(root, 'assets', 'android-icons');
const densities = ['mipmap-mdpi', 'mipmap-hdpi', 'mipmap-xhdpi', 'mipmap-xxhdpi', 'mipmap-xxxhdpi'];

for (const density of densities) {
  const srcDir = path.join(iconsSrcRoot, density);
  const dstDir = path.join(androidRes, density);
  if (!fs.existsSync(srcDir)) continue;
  fs.mkdirSync(dstDir, { recursive: true });
  for (const file of fs.readdirSync(srcDir)) {
    fs.copyFileSync(path.join(srcDir, file), path.join(dstDir, file));
  }
}

// Update adaptive icon XMLs to use #FFFFFF background + our foreground PNG
const anydpiDir = path.join(androidRes, 'mipmap-anydpi-v26');
fs.mkdirSync(anydpiDir, { recursive: true });
const adaptiveIconXml = `<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/ic_launcher_background" />
    <foreground android:drawable="@mipmap/ic_launcher_foreground" />
</adaptive-icon>
`;
fs.writeFileSync(path.join(anydpiDir, 'ic_launcher.xml'), adaptiveIconXml, 'utf8');
fs.writeFileSync(path.join(anydpiDir, 'ic_launcher_round.xml'), adaptiveIconXml, 'utf8');
console.log('✓ Installed custom Resume Matcher PNG launcher icons across all Android mipmap densities');
