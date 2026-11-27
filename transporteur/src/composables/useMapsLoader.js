/**
 * Charge le script Google Maps une seule fois via une balise <script> classique.
 * Retourne une Promise qui se résout quand google.maps.places est disponible.
 */
let mapsPromise = null

export function loadGoogleMaps() {
  if (mapsPromise) return mapsPromise

  mapsPromise = new Promise((resolve, reject) => {
    // Déjà chargé (ex: hot-reload)
    if (window.google?.maps?.places) {
      resolve()
      return
    }

    const callbackName = '__googleMapsReady'
    window[callbackName] = () => {
      delete window[callbackName]
      resolve()
    }

    const script = document.createElement('script')
    script.src = `https://maps.googleapis.com/maps/api/js?key=${import.meta.env.VITE_GOOGLE_MAPS_API_KEY}&libraries=places&callback=${callbackName}&loading=async`
    script.async = true
    script.defer = true
    script.onerror = (e) => {
      mapsPromise = null   // permettre retry
      reject(e)
    }
    document.head.appendChild(script)
  })

  return mapsPromise
}
