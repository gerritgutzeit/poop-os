<script setup lang="ts">
import { t } from "../i18n"
import { computed } from "vue"
import type { GeoPoint } from "../geo/cluster"
const props = defineProps<{ points: GeoPoint[] }>()
// Scale about the median. Isolated travel points should not flatten the local picture.
const radar = computed(() => {
  const median = (a: number[]) => a.sort((x, y) => x - y)[Math.floor(a.length / 2)] || 0
  const lat = median(props.points.map((p) => p.latitude)),
    lon = median(props.points.map((p) => p.longitude))
  const data = props.points.map((p) => {
    const x = (p.longitude - lon) * 111320 * Math.cos((lat * Math.PI) / 180),
      y = (lat - p.latitude) * 111320
    return { x, y, d: Math.hypot(x, y) }
  })
  const dist = data.map((p) => p.d).sort((a, b) => a - b)
  const radius = Math.max(
    100,
    Math.ceil((dist[Math.max(0, Math.ceil(data.length * 0.9) - 1)] || 0) / 100) * 100,
  )
  return {
    radius,
    dots: data
      .filter((p) => p.d <= radius)
      .map((p) => ({ x: (p.x * 115) / radius, y: (p.y * 115) / radius })),
  }
})
</script>
<template>
  <svg
    viewBox="-180 -146 360 292"
    class="radar"
    role="img"
    :aria-label="
      t('{n} Punkte im Radius von {r} Metern um die mittlere Position', {
        n: radar.dots.length,
        r: radar.radius,
      })
    "
  >
    <defs>
      <radialGradient id="field">
        <stop stop-color="#00e676" stop-opacity=".14" />
        <stop offset="1" stop-color="#00e676" stop-opacity="0" />
      </radialGradient>
      <linearGradient id="sweep" x1="0" x2="1" y1="0" y2=".3">
        <stop stop-color="#00e676" stop-opacity="0" />
        <stop offset="1" stop-color="#00e676" stop-opacity=".29" />
      </linearGradient>
    </defs>
    <circle r="130" fill="url(#field)" />
    <g fill="none" stroke="#394344" stroke-width=".75">
      <circle v-for="r in [29, 58, 87, 116, 129]" :r="r" :key="r" />
      <path d="M-154 0H154 M0 -129V129 M-91 -91L91 91M-91 91L91 -91" />
      <path
        v-for="i in 120"
        :key="i"
        :transform="'rotate(' + i * 3 + ')'"
        :d="i % 5 ? 'M0 -123V-125' : 'M0 -120V-126'"
        stroke="#78827f"
      />
    </g>
    <path d="M0 0 L-31 -112 A116 116 0 0 1 82 -82Z" fill="url(#sweep)" />
    <path d="M0 0L82 -82" stroke="#00e676" stroke-width="1.25" />
    <circle v-for="(p, i) in radar.dots" :key="i" :cx="p.x" :cy="p.y" r="2.35" fill="#42ef9d" opacity=".8" />
    <circle
      v-if="radar.dots[0]"
      :cx="radar.dots[0].x"
      :cy="radar.dots[0].y"
      r="6"
      stroke="white"
      fill="none"
    />
    <g fill="#b9c3bf" font-size="9" font-family="monospace" text-anchor="middle">
      <text y="-135">N</text>
      <text x="-164" y="3">W</text>
      <text x="164" y="3">{{ t("O") }}</text>
      <text y="142">{{ radar.radius }} {{ t("M") }}</text>
    </g>
  </svg>
</template>
