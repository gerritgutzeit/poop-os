<script setup lang="ts">
import { t } from "../i18n"
import { mapsEnabled } from "../maps"
</script>

<template>
  <div class="map-permission">
    <small>OpenFreeMap <i>//</i> OpenStreetMap</small>
    <p>
      {{
        t("OpenFreeMap sieht deine IP-Adresse und den Kartenausschnitt. Karten für diese Sitzung aktivieren?")
      }}
    </p>
    <button class="action" type="button" @click="mapsEnabled = true">{{ t("Karte laden") }} ↗</button>
  </div>
</template>

<style scoped>
.map-permission {
  position: absolute;
  inset: 0;
  display: grid;
  place-content: center;
  justify-items: start;
  gap: 12px;
  padding: clamp(16px, 5vw, 36px);
  background: #161c20;
}
.map-permission p {
  max-width: 46ch;
  margin: 0;
  color: #e4e6e7;
  line-height: 1.4;
}
</style>
