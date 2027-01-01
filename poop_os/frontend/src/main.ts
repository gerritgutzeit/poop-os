import "@fontsource-variable/inter-tight"
import "@fontsource/ibm-plex-mono/latin-400.css"
import "@fontsource/barlow-condensed/latin-700.css"
import { createApp } from "vue"
import "./style.css"

if (location.pathname.endsWith("/api-docs")) {
  import("./docs/ApiDocs.vue").then(({ default: Docs }) => createApp(Docs).mount("#app"))
} else if (!location.pathname.endsWith("/")) {
  location.replace(location.pathname + "/")
} else {
  Promise.all([import("./App.vue"), import("maplibre-gl/dist/maplibre-gl.css")]).then(([{ default: App }]) =>
    createApp(App).mount("#app"),
  )
}
