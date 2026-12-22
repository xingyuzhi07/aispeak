<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import * as THREE from 'three'
import emmaUrl from '../assets/examiners/emma.webp'
import danielUrl from '../assets/examiners/daniel.webp'

const props = withDefaults(defineProps<{
  variant?: 'hero' | 'compact'
  speaking?: boolean
  status?: string
  gender?: 'female' | 'male'
  ambient?: boolean
}>(), { variant: 'hero', speaking: false, status: '', gender: 'female', ambient: true })

const examiner = computed(() => props.gender === 'male'
  ? { name: 'Daniel', title: 'AI 口语考官', photo: danielUrl, quote: 'Take your time. When you are ready, tell me about a skill you learned from someone.' }
  : { name: 'Emma', title: 'AI 口语考官', photo: emmaUrl, quote: 'Take your time. When you are ready, tell me about a skill you learned from someone.' })
const statusText = computed(() => props.status || (props.speaking ? '考官正在说话' : '正在倾听'))
const sceneLabel = computed(() => `${examiner.value.name}，${examiner.value.title}，${statusText.value}`)

const canvasHost = ref<HTMLDivElement | null>(null)
let renderer: THREE.WebGLRenderer | undefined
let scene: THREE.Scene | undefined
let camera: THREE.PerspectiveCamera | undefined
let points: THREE.Points | undefined
let frame = 0
let observer: ResizeObserver | undefined
let clock: THREE.Clock | undefined
let disposed = false
let pageVisible = typeof document !== 'undefined' ? !document.hidden : true
const reducedMotion = typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches

function buildParticles() {
  const count = props.variant === 'compact' ? 90 : 260
  const positions = new Float32Array(count * 3)
  const colors = new Float32Array(count * 3)
  const palette = [new THREE.Color('#f3b09b'), new THREE.Color('#ddf66f'), new THREE.Color('#bfe8cf'), new THREE.Color('#ffffff')]
  for (let index = 0; index < count; index += 1) {
    positions[index * 3] = (Math.random() - 0.5) * 14
    positions[index * 3 + 1] = (Math.random() - 0.5) * 12
    positions[index * 3 + 2] = (Math.random() - 0.5) * 6
    const color = palette[index % palette.length]
    colors[index * 3] = color.r
    colors[index * 3 + 1] = color.g
    colors[index * 3 + 2] = color.b
  }
  const geometry = new THREE.BufferGeometry()
  geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3))
  geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3))
  const material = new THREE.PointsMaterial({ size: 0.07, vertexColors: true, transparent: true, opacity: 0.55, depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true })
  return new THREE.Points(geometry, material)
}

function resize() {
  if (!renderer || !camera || !canvasHost.value) return
  const width = canvasHost.value.clientWidth
  const height = canvasHost.value.clientHeight
  if (!width || !height) return
  renderer.setSize(width, height, false)
  camera.aspect = width / height
  camera.updateProjectionMatrix()
  renderer.render(scene!, camera)
}

function animate() {
  if (disposed || !renderer || !scene || !camera || !points || !pageVisible) {
    frame = 0
    return
  }
  frame = requestAnimationFrame(animate)
  const elapsed = clock?.getElapsedTime() ?? 0
  if (!reducedMotion) {
    points.rotation.y = elapsed * 0.035
    points.rotation.x = Math.sin(elapsed * 0.12) * 0.06
    points.position.y = Math.sin(elapsed * 0.35) * 0.12
  }
  renderer.render(scene, camera)
}

function onVisibilityChange() {
  pageVisible = !document.hidden
  if (pageVisible && !disposed) {
    clock?.getDelta()
    if (!frame) animate()
  }
}

function cleanup() {
  if (disposed) return
  disposed = true
  cancelAnimationFrame(frame)
  frame = 0
  observer?.disconnect()
  observer = undefined
  document.removeEventListener('visibilitychange', onVisibilityChange)
  points?.geometry.dispose()
  ;(points?.material as THREE.Material | undefined)?.dispose()
  renderer?.dispose()
  renderer?.domElement.remove()
  renderer = undefined
  scene = undefined
  camera = undefined
  points = undefined
  clock = undefined
}

onMounted(() => {
  if (!props.ambient || !canvasHost.value) return
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'low-power' })
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.5))
    renderer.setClearColor(0x000000, 0)
    renderer.outputColorSpace = THREE.SRGBColorSpace
    renderer.domElement.setAttribute('aria-hidden', 'true')
    canvasHost.value.appendChild(renderer.domElement)
    scene = new THREE.Scene()
    camera = new THREE.PerspectiveCamera(42, 1, 0.1, 60)
    camera.position.set(0, 0, 8)
    points = buildParticles()
    scene.add(points)
    clock = new THREE.Clock()
    observer = new ResizeObserver(resize)
    observer.observe(canvasHost.value)
    document.addEventListener('visibilitychange', onVisibilityChange)
    resize()
    if (reducedMotion) renderer.render(scene, camera)
    else animate()
  } catch {
    cleanup()
  }
})

onUnmounted(cleanup)
</script>

<template>
  <div v-if="variant === 'hero'" class="examiner examiner--hero" role="img" :aria-label="sceneLabel">
    <div class="examiner__aura" aria-hidden="true"><i /><i /><i /></div>
    <div v-if="ambient" ref="canvasHost" class="examiner__particles" aria-hidden="true" />
    <figure class="examiner__frame">
      <img class="examiner__photo" :src="examiner.photo" :alt="`${examiner.name}，${examiner.title}`" draggable="false" />
      <span class="examiner__veil" aria-hidden="true" />
      <span class="examiner__light" aria-hidden="true" />
    </figure>
    <div class="examiner__top">
      <span class="examiner__identity"><i class="examiner__dot" :class="{ 'is-speaking': speaking }" /><strong>{{ examiner.name }}</strong><small>{{ examiner.title }}</small></span>
      <span class="examiner__state" :class="{ 'is-speaking': speaking }"><span class="examiner__eq" aria-hidden="true"><b /><b /><b /><b /></span>{{ statusText }}</span>
    </div>
    <div class="examiner__bubble">
      <small>考官提问 · 示例</small>
      <p>{{ examiner.quote }}</p>
    </div>
  </div>

  <div v-else class="examiner examiner--compact" role="img" :aria-label="sceneLabel">
    <div v-if="ambient" ref="canvasHost" class="examiner__particles" aria-hidden="true" />
    <div class="examiner__compact-card">
      <figure class="examiner__compact-photo">
        <img :src="examiner.photo" :alt="`${examiner.name}，${examiner.title}`" draggable="false" />
        <span class="examiner__compact-ring" :class="{ 'is-speaking': speaking }" aria-hidden="true" />
      </figure>
      <div class="examiner__compact-meta">
        <strong>{{ examiner.name }}</strong>
        <small>{{ examiner.title }}</small>
        <span class="examiner__state" :class="{ 'is-speaking': speaking }"><span class="examiner__eq" aria-hidden="true"><b /><b /><b /><b /></span>{{ statusText }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.examiner { position: relative; width: 100%; min-width: 0; }
.examiner--hero { height: 590px; isolation: isolate; }
.examiner__aura { position: absolute; inset: 4% 0 6% 6%; z-index: -2; filter: blur(46px); opacity: .75; pointer-events: none; }
.examiner__aura i { position: absolute; border-radius: 50%; animation: aura-drift 12s ease-in-out infinite alternate; }
.examiner__aura i:nth-child(1) { width: 52%; height: 46%; top: 6%; right: 4%; background: rgba(243, 176, 155, .55); }
.examiner__aura i:nth-child(2) { width: 46%; height: 42%; bottom: 4%; left: 4%; background: rgba(191, 232, 207, .7); animation-delay: -4s; }
.examiner__aura i:nth-child(3) { width: 34%; height: 34%; top: 34%; right: 36%; background: rgba(221, 246, 111, .38); animation-delay: -8s; }
.examiner__particles { position: absolute; inset: 0; z-index: 0; pointer-events: none; }
.examiner__particles :deep(canvas) { width: 100%; height: 100%; display: block; }
.examiner__frame { position: absolute; inset: 2% 4% 4% 6%; z-index: 1; margin: 0; overflow: hidden; border: 1px solid rgba(255, 255, 255, .65); border-radius: 34px; background: linear-gradient(160deg, #f7e9df, #e9e3d8); box-shadow: 0 34px 90px rgba(56, 42, 30, .18), 0 2px 0 rgba(255, 255, 255, .6) inset; }
.examiner__photo { width: 100%; height: 100%; display: block; object-fit: cover; object-position: 50% 22%; animation: portrait-breathe 9s ease-in-out infinite; transform-origin: 50% 40%; }
.examiner__veil { position: absolute; inset: 0; background: linear-gradient(180deg, rgba(17, 37, 30, .14) 0%, transparent 26%, transparent 56%, rgba(13, 32, 26, .72) 100%); }
.examiner__light { position: absolute; inset: 0; background: radial-gradient(circle at 78% 16%, rgba(255, 244, 228, .5), transparent 38%); mix-blend-mode: soft-light; pointer-events: none; }
.examiner__top { position: absolute; top: calc(2% + 22px); right: calc(4% + 22px); left: calc(6% + 22px); z-index: 3; display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.examiner__identity, .examiner__state { display: inline-flex; align-items: center; gap: 7px; padding: 8px 13px; border: 1px solid rgba(255, 255, 255, .42); border-radius: var(--radius-pill); color: #fff; background: rgba(18, 39, 32, .46); backdrop-filter: blur(14px); font-size: var(--text-xs); font-weight: 650; white-space: nowrap; }
.examiner__identity small { color: rgba(255, 255, 255, .76); font-size: var(--text-2xs); font-weight: 500; }
.examiner__dot { width: 7px; height: 7px; border-radius: 50%; background: #a9e2c4; box-shadow: 0 0 0 4px rgba(169, 226, 196, .18); }
.examiner__dot.is-speaking { background: var(--lime); box-shadow: 0 0 0 4px rgba(221, 246, 111, .22); animation: dot-pulse 1.1s ease-in-out infinite; }
.examiner__state { color: rgba(255, 255, 255, .9); font-weight: 550; }
.examiner__state.is-speaking { color: var(--lime); }
.examiner__eq { display: inline-flex; align-items: center; gap: 2px; height: 12px; }
.examiner__eq b { width: 2.5px; height: 4px; border-radius: 3px; background: currentColor; transform-origin: bottom; }
.examiner__state.is-speaking .examiner__eq b { animation: eq-bounce .9s ease-in-out infinite; }
.examiner__state.is-speaking .examiner__eq b:nth-child(2) { animation-delay: -.22s; }
.examiner__state.is-speaking .examiner__eq b:nth-child(3) { animation-delay: -.44s; }
.examiner__state.is-speaking .examiner__eq b:nth-child(4) { animation-delay: -.66s; }
.examiner__bubble { position: absolute; right: calc(4% + 20px); bottom: calc(4% + 20px); left: calc(6% + 20px); z-index: 3; padding: 17px 20px; border: 1px solid rgba(255, 255, 255, .24); border-radius: 22px; color: #fff; background: rgba(12, 31, 25, .62); box-shadow: 0 18px 44px rgba(8, 22, 17, .26); backdrop-filter: blur(18px) saturate(1.15); }
.examiner__bubble small { display: block; color: var(--lime); font-size: var(--text-2xs); font-weight: 700; letter-spacing: 1.2px; }
.examiner__bubble p { margin-top: 7px; font-family: var(--font-editorial); font-size: clamp(15px, 1.35vw, 18px); line-height: 1.55; text-wrap: balance; }

.examiner--compact { width: 100%; }
.examiner__particles { position: absolute; inset: -12px; z-index: 0; opacity: .9; }
.examiner__compact-card { position: relative; z-index: 1; display: flex; flex-direction: column; align-items: center; gap: 10px; padding: 13px 12px 12px; border: 1px solid rgba(255, 255, 255, .14); border-radius: 26px; background: linear-gradient(180deg, rgba(255, 255, 255, .09), rgba(255, 255, 255, .035)); box-shadow: 0 20px 46px rgba(4, 16, 12, .32), 0 1px 0 rgba(255, 255, 255, .12) inset; backdrop-filter: blur(16px); }
.examiner__compact-photo { position: relative; width: 128px; height: 152px; margin: 0; }
.examiner__compact-photo img { width: 100%; height: 100%; display: block; border-radius: 46% 46% 42% 42% / 40% 40% 34% 34%; object-fit: cover; object-position: 50% 20%; border: 2px solid rgba(255, 255, 255, .64); box-shadow: 0 14px 32px rgba(3, 14, 10, .38); animation: portrait-breathe 8s ease-in-out infinite; }
.examiner__compact-ring { position: absolute; inset: -7px; border-radius: 46% 46% 42% 42% / 40% 40% 34% 34%; border: 1.5px solid rgba(221, 246, 111, .2); transition: border-color .25s, box-shadow .25s; }
.examiner__compact-ring.is-speaking { border-color: rgba(221, 246, 111, .72); box-shadow: 0 0 0 6px rgba(221, 246, 111, .08), 0 0 30px rgba(221, 246, 111, .24); animation: ring-pulse 1.4s ease-in-out infinite; }
.examiner__compact-meta { display: flex; flex-direction: column; align-items: center; gap: 2px; text-align: center; }
.examiner__compact-meta strong { color: #fff; font-size: var(--text-sm); }
.examiner__compact-meta small { color: rgba(232, 244, 237, .68); font-size: var(--text-2xs); }
.examiner__compact-meta .examiner__state { margin-top: 7px; padding: 5px 10px; border-color: rgba(255, 255, 255, .14); background: rgba(255, 255, 255, .07); color: rgba(240, 248, 243, .88); font-size: var(--text-2xs); }
.examiner__compact-meta .examiner__state.is-speaking { color: var(--lime); }

@keyframes aura-drift { from { transform: translate3d(-4%, -3%, 0) scale(1); } to { transform: translate3d(5%, 4%, 0) scale(1.12); } }
@keyframes portrait-breathe { 0%, 100% { transform: scale(1.015); } 50% { transform: scale(1.055); } }
@keyframes dot-pulse { 50% { opacity: .55; } }
@keyframes eq-bounce { 0%, 100% { height: 4px; } 50% { height: 12px; } }
@keyframes ring-pulse { 50% { transform: scale(1.025); box-shadow: 0 0 0 10px rgba(221, 246, 111, .04), 0 0 36px rgba(221, 246, 111, .3); } }

@media (max-width: 1100px) { .examiner--hero { height: 520px; } }
@media (max-width: 720px) {
  .examiner--hero { height: 440px; }
  .examiner__frame { inset: 0; border-radius: 26px; }
  .examiner__top { top: 14px; right: 14px; left: 14px; }
  .examiner__bubble { right: 14px; bottom: 14px; left: 14px; padding: 14px 16px; border-radius: 18px; }
  .examiner__identity small { display: none; }
}
@media (max-width: 420px) { .examiner--hero { height: 400px; } .examiner__state { font-size: var(--text-2xs); } }
@media (prefers-reduced-motion: reduce) {
  .examiner__aura i, .examiner__photo, .examiner__compact-photo img, .examiner__dot.is-speaking, .examiner__state.is-speaking .examiner__eq b, .examiner__compact-ring.is-speaking { animation: none; }
}
</style>
