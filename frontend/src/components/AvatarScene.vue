<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { UserRound } from '@lucide/vue'
import * as THREE from 'three'

const props = withDefaults(defineProps<{ compact?: boolean; speaking?: boolean; status?: string }>(), {
  compact: false,
  speaking: true,
  status: '',
})
const statusText = computed(() => props.status || (props.speaking ? '考官说话中' : '正在倾听'))
const sceneLabel = computed(() => `电脑中的 3D 虚拟考官 Alex，${statusText.value}`)
const host = ref<HTMLDivElement | null>(null)
const canvasHost = ref<HTMLDivElement | null>(null)
const webglFailed = ref(false)
let renderer: THREE.WebGLRenderer | undefined
let scene: THREE.Scene | undefined
let camera: THREE.PerspectiveCamera | undefined
let laptop: THREE.Group | undefined
let examiner: THREE.Group | undefined
let head: THREE.Group | undefined
let mouth: THREE.Mesh | undefined
let eyes: THREE.Mesh[] = []
let frame = 0
let resizeObserver: ResizeObserver | undefined
let clock: THREE.Clock | undefined
let disposed = false
let pageVisible = !document.hidden
const pointer = { x: 0, y: 0 }
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches

function material(color: string, roughness = 0.72, metalness = 0) {
  return new THREE.MeshStandardMaterial({ color, roughness, metalness })
}
function mesh(geometry: THREE.BufferGeometry, surface: THREE.Material, position: [number, number, number], scale?: [number, number, number]) {
  const item = new THREE.Mesh(geometry, surface)
  item.position.set(...position)
  if (scale) item.scale.set(...scale)
  item.castShadow = true
  item.receiveShadow = true
  return item
}
function box(size: [number, number, number], surface: THREE.Material, position: [number, number, number]) {
  return mesh(new THREE.BoxGeometry(...size), surface, position)
}
function sphere(radius: number, surface: THREE.Material, position: [number, number, number], scale?: [number, number, number]) {
  return mesh(new THREE.SphereGeometry(radius, 32, 24), surface, position, scale)
}
function createExaminer() {
  const person = new THREE.Group()
  const skin = material('#d9a07e', 0.86)
  const skinSoft = material('#e4ae8c', 0.88)
  const hair = material('#33251f', 0.94)
  const beard = new THREE.MeshStandardMaterial({ color: '#5b4137', roughness: 1, transparent: true, opacity: 0.62 })
  const suit = material('#555b60', 0.92)
  const suitDark = material('#41474c', 0.92)
  const shirt = material('#f3f0e8', 0.9)
  const tie = material('#173d68', 0.78)
  const eyeWhite = material('#f7f3e9', 0.7)
  const iris = material('#2d211d', 0.75)
  const mouthDark = material('#512c2c', 0.9)

  const shoulders = sphere(1, suit, [0, -0.82, 0], [1.24, 0.66, 0.43])
  person.add(shoulders)
  const leftLapel = box([0.5, 0.78, 0.09], suitDark, [-0.37, -0.63, 0.39])
  leftLapel.rotation.z = -0.36
  const rightLapel = box([0.5, 0.78, 0.09], suitDark, [0.37, -0.63, 0.39])
  rightLapel.rotation.z = 0.36
  person.add(leftLapel, rightLapel)
  const shirtFront = mesh(new THREE.CylinderGeometry(0.29, 0.48, 0.92, 6), shirt, [0, -0.63, 0.38])
  person.add(shirtFront)
  const tieBody = box([0.14, 0.65, 0.07], tie, [0, -0.74, 0.64])
  const tieKnot = mesh(new THREE.ConeGeometry(0.13, 0.2, 4), tie, [0, -0.36, 0.64])
  tieKnot.rotation.z = Math.PI
  person.add(tieBody, tieKnot)
  person.add(mesh(new THREE.CylinderGeometry(0.25, 0.28, 0.42, 24), skin, [0, -0.14, 0]))

  const headGroup = new THREE.Group()
  headGroup.position.y = 0.48
  const face = sphere(0.72, skinSoft, [0, 0, 0], [0.9, 1.08, 0.88])
  headGroup.add(face)
  const beardMesh = mesh(new THREE.SphereGeometry(0.725, 32, 20, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2), beard, [0, -0.01, 0.006], [0.9, 1.07, 0.89])
  headGroup.add(beardMesh)
  headGroup.add(sphere(0.14, skin, [-0.65, -0.02, 0], [0.45, 0.8, 0.55]))
  headGroup.add(sphere(0.14, skin, [0.65, -0.02, 0], [0.45, 0.8, 0.55]))

  const hairCap = sphere(0.69, hair, [0, 0.44, -0.05], [0.94, 0.58, 0.88])
  headGroup.add(hairCap)
  const fringePositions: Array<[number, number, number, number]> = [
    [-0.43, 0.48, 0.42, -0.22], [-0.22, 0.58, 0.5, -0.12], [0.02, 0.61, 0.51, 0.06], [0.26, 0.56, 0.46, 0.2], [0.46, 0.43, 0.36, 0.28],
  ]
  fringePositions.forEach(([x, y, z, rotation]) => {
    const lock = sphere(0.22, hair, [x, y, z], [1.15, 0.55, 0.48])
    lock.rotation.z = rotation
    headGroup.add(lock)
  })

  const localEyes: THREE.Mesh[] = []
  ;[-0.25, 0.25].forEach((x) => {
    const eye = sphere(0.115, eyeWhite, [x, 0.12, 0.6], [1.08, 0.82, 0.45])
    const pupil = sphere(0.055, iris, [x, 0.115, 0.675], [0.88, 1, 0.38])
    const brow = box([0.25, 0.035, 0.035], hair, [x, 0.33, 0.59])
    brow.rotation.z = x < 0 ? -0.08 : 0.08
    headGroup.add(eye, pupil, brow)
    localEyes.push(eye, pupil)
  })
  const nose = sphere(0.12, skin, [0, -0.09, 0.66], [0.75, 1.25, 0.8])
  headGroup.add(nose)
  const leftMustache = sphere(0.12, hair, [-0.085, -0.25, 0.655], [1, 0.25, 0.28])
  leftMustache.rotation.z = -0.16
  const rightMustache = sphere(0.12, hair, [0.085, -0.25, 0.655], [1, 0.25, 0.28])
  rightMustache.rotation.z = 0.16
  headGroup.add(leftMustache, rightMustache)
  const mouthMesh = sphere(0.17, mouthDark, [0, -0.4, 0.66], [1.05, 0.28, 0.25])
  const teeth = box([0.22, 0.035, 0.018], material('#f6eee4', 0.8), [0, -0.375, 0.71])
  headGroup.add(mouthMesh, teeth)
  person.add(headGroup)
  person.position.set(0, 0.35, 0.22)
  return { person, headGroup, mouthMesh, localEyes, teeth }
}

function createLaptop() {
  const group = new THREE.Group()
  const frameMaterial = material('#173f36', 0.5, 0.18)
  const aluminum = material('#c7d2cd', 0.35, 0.6)
  const keys = material('#31544b', 0.68, 0.1)
  const screenMaterial = new THREE.MeshStandardMaterial({ color: '#edf2ef', roughness: 0.92, emissive: '#dce9e2', emissiveIntensity: 0.18 })
  group.add(box([5.7, 3.7, 0.18], frameMaterial, [0, 0.63, 0]))
  group.add(box([5.34, 3.31, 0.035], screenMaterial, [0, 0.65, 0.108]))
  group.add(sphere(0.035, keys, [0, 2.38, 0.12]))
  group.add(box([5.85, 0.18, 3.55], aluminum, [0, -1.29, 1.55]))
  group.add(box([1.55, 0.025, 0.82], material('#b1c0b9', 0.48, 0.35), [0, -1.185, 2.47]))
  const keyGeometry = new THREE.BoxGeometry(0.38, 0.055, 0.3)
  for (let row = 0; row < 4; row += 1) {
    for (let column = 0; column < 11; column += 1) {
      const key = mesh(keyGeometry, keys, [-2.05 + column * 0.41, -1.165, 0.43 + row * 0.39])
      group.add(key)
    }
  }
  group.add(box([1.6, 0.06, 0.31], keys, [0, -1.15, 1.98]))
  const examinerParts = createExaminer()
  group.add(examinerParts.person)
  head = examinerParts.headGroup
  mouth = examinerParts.mouthMesh
  eyes = examinerParts.localEyes
  examiner = examinerParts.person
  return group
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
function onPointerMove(event: PointerEvent) {
  if (!host.value || reducedMotion) return
  const bounds = host.value.getBoundingClientRect()
  pointer.x = ((event.clientX - bounds.left) / bounds.width - 0.5) * 2
  pointer.y = ((event.clientY - bounds.top) / bounds.height - 0.5) * 2
}
function onPointerLeave() {
  pointer.x = 0
  pointer.y = 0
}
function onVisibilityChange() {
  pageVisible = !document.hidden
  if (pageVisible && !disposed) {
    clock?.getDelta()
    if (!frame) animate()
  }
}
function animate() {
  if (disposed || !renderer || !scene || !camera || !laptop || !pageVisible) {
    frame = 0
    return
  }
  frame = requestAnimationFrame(animate)
  const elapsed = clock?.getElapsedTime() ?? 0
  if (!reducedMotion) {
    laptop.rotation.y += ((-0.18 + pointer.x * 0.07 + Math.sin(elapsed * 0.42) * 0.025) - laptop.rotation.y) * 0.045
    laptop.rotation.x += ((pointer.y * 0.025) - laptop.rotation.x) * 0.045
    laptop.position.y = Math.sin(elapsed * 0.75) * 0.045
    if (head) {
      head.rotation.y = Math.sin(elapsed * 0.65) * 0.045
      head.rotation.x = Math.sin(elapsed * 1.1) * 0.018
    }
    if (examiner) examiner.position.y = 0.35 + Math.sin(elapsed * 1.25) * 0.012
    if (mouth) {
      const target = props.speaking ? 0.28 + (Math.abs(Math.sin(elapsed * 8.5)) + Math.abs(Math.sin(elapsed * 5.2))) * 0.38 : 0.18
      mouth.scale.y += (target - mouth.scale.y) * 0.45
    }
    const blinking = Math.sin(elapsed * 1.63) > 0.988
    eyes.forEach((eye) => { eye.scale.y = blinking ? 0.12 : 1 })
  }
  renderer.render(scene, camera)
}

watch(() => props.speaking, () => {
  if (reducedMotion && mouth) {
    mouth.scale.y = props.speaking ? 0.8 : 0.18
    renderer?.render(scene!, camera!)
  }
})

function cleanup() {
  if (disposed) return
  disposed = true
  cancelAnimationFrame(frame)
  frame = 0
  resizeObserver?.disconnect()
  resizeObserver = undefined
  host.value?.removeEventListener('pointermove', onPointerMove)
  host.value?.removeEventListener('pointerleave', onPointerLeave)
  document.removeEventListener('visibilitychange', onVisibilityChange)
  scene?.traverse((object) => {
    if (object instanceof THREE.Mesh) {
      object.geometry.dispose()
      const materials = Array.isArray(object.material) ? object.material : [object.material]
      materials.forEach((item) => item.dispose())
    }
  })
  renderer?.dispose()
  renderer?.domElement.remove()
  renderer = undefined
  scene = undefined
  camera = undefined
  laptop = undefined
  examiner = undefined
  head = undefined
  mouth = undefined
  eyes = []
  clock = undefined
}

onMounted(() => {
  if (!canvasHost.value) return
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' })
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, props.compact ? 1.25 : 1.65))
    renderer.outputColorSpace = THREE.SRGBColorSpace
    renderer.shadowMap.enabled = !props.compact
    renderer.shadowMap.type = THREE.PCFSoftShadowMap
    renderer.domElement.setAttribute('aria-hidden', 'true')
    canvasHost.value.appendChild(renderer.domElement)
    scene = new THREE.Scene()
    camera = new THREE.PerspectiveCamera(31, 1, 0.1, 100)
    camera.position.set(4.2, 3.1, 11.4)
    camera.lookAt(0, 0.15, 0.7)
    scene.add(new THREE.HemisphereLight('#f8fff9', '#668175', 2.2))
    const keyLight = new THREE.DirectionalLight('#ffffff', 3.2)
    keyLight.position.set(-4, 7, 8)
    keyLight.castShadow = !props.compact
    scene.add(keyLight)
    const fillLight = new THREE.DirectionalLight('#ddf66f', 0.65)
    fillLight.position.set(5, 1, 4)
    scene.add(fillLight)
    laptop = createLaptop()
    laptop.rotation.y = -0.18
    scene.add(laptop)
    const floor = mesh(new THREE.PlaneGeometry(18, 14), new THREE.ShadowMaterial({ color: '#143c32', opacity: 0.13 }), [0, -1.42, 1])
    floor.rotation.x = -Math.PI / 2
    floor.receiveShadow = true
    scene.add(floor)
    clock = new THREE.Clock()
    resizeObserver = new ResizeObserver(resize)
    resizeObserver.observe(canvasHost.value)
    host.value?.addEventListener('pointermove', onPointerMove)
    host.value?.addEventListener('pointerleave', onPointerLeave)
    document.addEventListener('visibilitychange', onVisibilityChange)
    resize()
    if (reducedMotion) renderer.render(scene, camera)
    else animate()
  } catch {
    cleanup()
    webglFailed.value = true
  }
})

onUnmounted(cleanup)
</script>

<template>
  <div ref="host" class="avatar-scene" :class="{ 'avatar-scene--compact': compact }" role="img" :aria-label="sceneLabel">
    <div ref="canvasHost" class="avatar-canvas" />
    <div v-if="webglFailed" class="avatar-fallback"><UserRound :size="compact ? 36 : 62" /><span>3D 考官静态模式</span></div>
    <div class="avatar-caption"><span class="avatar-caption__status" :class="{ 'is-listening': !speaking }"><i />{{ statusText }}</span><div><strong>Alex</strong><small>AI 虚拟口语考官</small></div></div>
    <div v-if="!compact" class="avatar-badge avatar-badge--top">自然对话</div><div v-if="!compact" class="avatar-badge avatar-badge--bottom">实时反馈</div>
  </div>
</template>

<style scoped>
.avatar-scene { position: relative; width: 100%; height: 590px; min-width: 0; }
.avatar-canvas { position: absolute; inset: 0; }
.avatar-canvas :deep(canvas) { width: 100%; height: 100%; display: block; }
.avatar-caption { position: absolute; left: 50%; bottom: 6px; z-index: 2; display: flex; align-items: center; gap: 13px; padding: 10px 14px; border: 1px solid rgba(210,222,214,.9); border-radius: 12px; background: rgba(255,255,255,.88); box-shadow: 0 10px 30px rgba(28,61,48,.08); backdrop-filter: blur(10px); transform: translateX(-50%); white-space: nowrap; }
.avatar-caption__status { display: inline-flex; align-items: center; gap: 6px; padding: 6px 8px; border-radius: 7px; color: var(--forest); background: var(--mint); font-size: 10px; font-weight: 650; }
.avatar-caption__status i { width: 6px; height: 6px; border-radius: 50%; background: var(--success); animation: status-pulse 1.5s infinite; }
.avatar-caption__status.is-listening { color: var(--accent-dark); background: var(--accent-soft); }
.avatar-caption__status.is-listening i { background: var(--accent); }
.avatar-caption strong, .avatar-caption small { display: block; }
.avatar-caption strong { font-size: 13px; }
.avatar-caption small { margin-top: 2px; color: var(--muted); font-size: 9px; }
.avatar-badge { position: absolute; z-index: 2; padding: 9px 13px; border: 1px solid var(--line); border-radius: 99px; color: var(--forest); background: rgba(255,255,255,.86); box-shadow: 0 8px 22px rgba(28,61,48,.06); font-size: 10px; font-weight: 650; backdrop-filter: blur(8px); animation: badge-float 4s ease-in-out infinite; }
.avatar-badge--top { top: 17%; right: 2%; transform: rotate(4deg); }
.avatar-badge--bottom { bottom: 23%; left: 0; transform: rotate(-5deg); animation-delay: -2s; }
.avatar-fallback { position: absolute; inset: 15% 10% 20%; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 12px; border: 8px solid var(--forest); border-radius: 18px; color: var(--forest); background: var(--mint-soft); }
.avatar-fallback span { font-size: 12px; }
.avatar-scene--compact { height: 230px; }
.avatar-scene--compact .avatar-caption { bottom: -2px; padding: 7px 10px; }
.avatar-scene--compact .avatar-caption__status { font-size: 8px; }
.avatar-scene--compact .avatar-caption strong { font-size: 11px; }
.avatar-scene--compact .avatar-caption small { font-size: 8px; }
@keyframes status-pulse { 50% { opacity: .35; } }
@keyframes badge-float { 50% { translate: 0 -8px; } }
@media (max-width: 1100px) { .avatar-scene { height: 520px; } }
@media (max-width: 720px) { .avatar-scene { height: 430px; } .avatar-badge--top { right: -2%; } .avatar-badge--bottom { left: -2%; } .avatar-scene--compact { height: 210px; } }
@media (max-width: 420px) { .avatar-scene { height: 370px; } .avatar-badge { display: none; } .avatar-caption { gap: 8px; } }
@media (prefers-reduced-motion: reduce) { .avatar-caption__status i, .avatar-badge { animation: none; } }
</style>
