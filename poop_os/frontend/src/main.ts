import "@fontsource-variable/inter-tight"
import "@fontsource/ibm-plex-mono/latin-400.css"
import "@fontsource/barlow-condensed/latin-700.css"
import { createApp } from "vue"
import App from "./App.vue"
import "maplibre-gl/dist/maplibre-gl.css"
import "./style.css"

if (!location.pathname.endsWith("/")) location.replace(location.pathname+"/")
else createApp(App).mount("#app")
