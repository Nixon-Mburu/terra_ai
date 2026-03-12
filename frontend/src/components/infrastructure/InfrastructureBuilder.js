import * as THREE from 'three'

// Procedural texture generators
function createBrickTexture() {
  const canvas = document.createElement('canvas')
  canvas.width = 512
  canvas.height = 512
  const ctx = canvas.getContext('2d')

  ctx.fillStyle = '#d4a574'
  ctx.fillRect(0, 0, 512, 512)

  // Brick pattern with weathering
  for (let row = 0; row < 16; row++) {
    for (let col = 0; col < 16; col++) {
      const x = col * 32 + (row % 2 ? 16 : 0)
      const y = row * 32
      ctx.strokeStyle = '#9d7960'
      ctx.lineWidth = 1
      ctx.strokeRect(x, y, 32, 32)

      if (Math.random() > 0.7) {
        ctx.fillStyle = 'rgba(0,0,0,0.1)'
        ctx.fillRect(x, y, 32, 32)
      }
    }
  }

  return new THREE.CanvasTexture(canvas)
}

function createRoofTexture() {
  const canvas = document.createElement('canvas')
  canvas.width = 256
  canvas.height = 256
  const ctx = canvas.getContext('2d')

  ctx.fillStyle = '#8b4513'
  ctx.fillRect(0, 0, 256, 256)

  for (let i = 0; i < 256; i += 16) {
    for (let j = 0; j < 256; j += 16) {
      ctx.fillStyle = (i / 16 + j / 16) % 2 === 0 ? '#7a3d0f' : '#9d5a21'
      ctx.fillRect(i, j, 16, 16)
    }
  }

  return new THREE.CanvasTexture(canvas)
}

function createWoodTexture() {
  const canvas = document.createElement('canvas')
  canvas.width = 256
  canvas.height = 256
  const ctx = canvas.getContext('2d')

  ctx.fillStyle = '#8b6f47'
  ctx.fillRect(0, 0, 256, 256)

  for (let i = 0; i < 256; i++) {
    for (let j = 0; j < 256; j++) {
      if (Math.sin(j * 0.05) * Math.cos(i * 0.02) > 0.7) {
        const offset = Math.random() * 20
        ctx.fillStyle = `rgb(${135 + offset}, ${111 + offset}, ${71 + offset})`
        ctx.fillRect(i, j, 1, 1)
      }
    }
  }

  return new THREE.CanvasTexture(canvas)
}

function createAsphaltTexture() {
  const canvas = document.createElement('canvas')
  canvas.width = 512
  canvas.height = 512
  const ctx = canvas.getContext('2d')

  ctx.fillStyle = '#333333'
  ctx.fillRect(0, 0, 512, 512)

  for (let i = 0; i < 5000; i++) {
    const x = Math.random() * 512
    const y = Math.random() * 512
    const gray = 20 + Math.random() * 40
    ctx.fillStyle = `rgb(${gray}, ${gray}, ${gray})`
    ctx.fillRect(x, y, 2 + Math.random() * 2, 2 + Math.random() * 2)
  }

  return new THREE.CanvasTexture(canvas)
}

// Tree with LOD system
function createTreeBillboard(x, z, terrain) {
  const group = new THREE.Group()

  const canvas = document.createElement('canvas')
  canvas.width = 256
  canvas.height = 256
  const ctx = canvas.getContext('2d')

  ctx.fillStyle = '#2d5016'
  ctx.beginPath()
  ctx.arc(128, 100, 80, 0, Math.PI * 2)
  ctx.fill()

  ctx.fillStyle = '#654321'
  ctx.fillRect(110, 150, 36, 100)

  const texture = new THREE.CanvasTexture(canvas)

  const geometry = new THREE.PlaneGeometry(15, 25)
  const material = new THREE.MeshStandardMaterial({
    map: texture,
    transparent: true,
    alphaTest: 0.5,
    side: THREE.DoubleSide,
    roughness: 0.8,
    metalness: 0
  })

  const quad1 = new THREE.Mesh(geometry, material)
  quad1.castShadow = true
  quad1.receiveShadow = true
  group.add(quad1)

  const quad2 = new THREE.Mesh(geometry, material)
  quad2.rotation.y = Math.PI / 4
  quad2.castShadow = true
  quad2.receiveShadow = true
  group.add(quad2)

  group.position.set(x, terrain.getHeightAt(x, z) + 8, z)
  return group
}

function createDetailedTree(x, z, terrain) {
  const group = new THREE.Group()

  const trunkGeometry = new THREE.CylinderGeometry(0.8, 1.0, 8, 8)
  const trunkMaterial = new THREE.MeshStandardMaterial({
    color: 0x8b6f47,
    metalness: 0.1,
    roughness: 0.9,
    map: createWoodTexture()
  })
  const trunk = new THREE.Mesh(trunkGeometry, trunkMaterial)
  trunk.castShadow = true
  trunk.receiveShadow = true
  trunk.position.y = 4

  const foliageGeometry = new THREE.SphereGeometry(5, 16, 16)
  const foliageMaterial = new THREE.MeshStandardMaterial({
    color: 0x3d6e2f,
    metalness: 0,
    roughness: 0.7
  })

  const foliage1 = new THREE.Mesh(foliageGeometry, foliageMaterial)
  foliage1.castShadow = true
  foliage1.receiveShadow = true
  foliage1.position.y = 8

  const foliage2 = new THREE.Mesh(foliageGeometry, foliageMaterial)
  foliage2.castShadow = true
  foliage2.receiveShadow = true
  foliage2.position.set(2, 6, 2)
  foliage2.scale.set(0.9, 0.9, 0.9)

  const foliage3 = new THREE.Mesh(foliageGeometry, foliageMaterial)
  foliage3.castShadow = true
  foliage3.receiveShadow = true
  foliage3.position.set(-2, 6, -2)
  foliage3.scale.set(0.9, 0.9, 0.9)

  const shadowGeometry = new THREE.CircleGeometry(6, 32)
  const shadowMaterial = new THREE.MeshStandardMaterial({
    color: 0x000000,
    transparent: true,
    opacity: 0.3,
    roughness: 1
  })
  const shadow = new THREE.Mesh(shadowGeometry, shadowMaterial)
  shadow.rotation.x = -Math.PI / 2
  shadow.position.y = 0.05
  shadow.receiveShadow = true

  group.add(trunk)
  group.add(foliage1)
  group.add(foliage2)
  group.add(foliage3)
  group.add(shadow)
  group.position.set(x, terrain.getHeightAt(x, z), z)

  return group
}

function createBuilding(x, z, height, terrain) {
  const group = new THREE.Group()

  const buildingGeometry = new THREE.BoxGeometry(8, height, 6)
  const buildingMaterial = new THREE.MeshStandardMaterial({
    color: 0xd4a574,
    metalness: 0.15,
    roughness: 0.6,
    map: createBrickTexture()
  })
  const building = new THREE.Mesh(buildingGeometry, buildingMaterial)
  building.castShadow = true
  building.receiveShadow = true
  building.position.y = height / 2

  const roofGeometry = new THREE.ConeGeometry(5.5, 3.5, 4)
  const roofMaterial = new THREE.MeshStandardMaterial({
    color: 0x8b4513,
    metalness: 0.2,
    roughness: 0.85,
    map: createRoofTexture()
  })
  const roof = new THREE.Mesh(roofGeometry, roofMaterial)
  roof.castShadow = true
  roof.position.y = height + 2

  const edgesGeometry = new THREE.BoxGeometry(8.2, height + 0.2, 6.2)
  const edgesMaterial = new THREE.MeshStandardMaterial({
    color: 0x4a4a4a,
    transparent: true,
    opacity: 0.1,
    roughness: 0.9
  })
  const edges = new THREE.Mesh(edgesGeometry, edgesMaterial)
  edges.position.y = height / 2

  group.add(building)
  group.add(roof)
  group.add(edges)
  group.position.set(x, terrain.getHeightAt(x, z), z)

  return group
}

function createLake(x, z, radius, terrain) {
  const lakeGeometry = new THREE.CircleGeometry(radius, 64)
  const lakeMaterial = new THREE.MeshStandardMaterial({
    color: 0x0d47a1,
    metalness: 0.6,
    roughness: 0.2,
    transparent: true,
    opacity: 0.85
  })
  const lake = new THREE.Mesh(lakeGeometry, lakeMaterial)
  lake.rotateX(-Math.PI / 2)
  lake.position.set(x, terrain.getHeightAt(x, z) + 0.1, z)
  lake.receiveShadow = true
  lake.castShadow = true

  return lake
}

function createRoad(startX, startZ, endX, endZ) {
  const distance = Math.sqrt(
    Math.pow(endX - startX, 2) + Math.pow(endZ - startZ, 2)
  )
  const roadGeometry = new THREE.PlaneGeometry(4, distance)
  const roadMaterial = new THREE.MeshStandardMaterial({
    color: 0x333333,
    metalness: 0.15,
    roughness: 0.85,
    map: createAsphaltTexture()
  })
  const road = new THREE.Mesh(roadGeometry, roadMaterial)
  road.rotateX(-Math.PI / 2)

  const midX = (startX + endX) / 2
  const midZ = (startZ + endZ) / 2
  road.position.set(midX, 0.02, midZ)

  const angle = Math.atan2(endZ - startZ, endX - startX)
  road.rotation.z = angle + Math.PI / 2

  road.receiveShadow = true
  road.castShadow = true

  const markingGeometry = new THREE.PlaneGeometry(0.3, distance * 0.8)
  const markingMaterial = new THREE.MeshStandardMaterial({
    color: 0xffff00,
    emissive: 0xffff00,
    emissiveIntensity: 0.3,
    metalness: 0.2,
    roughness: 0.5
  })
  const marking = new THREE.Mesh(markingGeometry, markingMaterial)
  marking.rotateX(-Math.PI / 2)
  marking.position.set(midX, 0.03, midZ)
  marking.rotation.z = angle + Math.PI / 2

  const group = new THREE.Group()
  group.add(road)
  group.add(marking)

  return group
}

export function createInfrastructure(scene, terrain) {
  const infrastructure = new THREE.Group()

  // Create buildings
  const buildingPositions = [
    { x: 15, z: 15, h: 8 },
    { x: -20, z: 20, h: 10 },
    { x: 25, z: -10, h: 7 },
    { x: -15, z: -25, h: 9 }
  ]

  buildingPositions.forEach((pos) => {
    infrastructure.add(createBuilding(pos.x, pos.z, pos.h, terrain))
  })

  // Create trees with LOD system
  const treePositions = [
    { x: 10, z: -15 },
    { x: -25, z: 10 },
    { x: 20, z: 20 },
    { x: -10, z: -20 },
    { x: 30, z: 5 },
    { x: 0, z: 25 },
    { x: -30, z: -15 },
    { x: 5, z: 10 }
  ]

  const treeLODs = []

  treePositions.forEach((pos) => {
    const lod = new THREE.LOD()

    const detailedTree = createDetailedTree(pos.x, pos.z, terrain)
    lod.addLevel(detailedTree, 0)

    const billboardTree = createTreeBillboard(pos.x, pos.z, terrain)
    lod.addLevel(billboardTree, 40)

    infrastructure.add(lod)
    treeLODs.push(lod)
  })

  // Create lakes
  infrastructure.add(createLake(-25, -25, 8, terrain))
  infrastructure.add(createLake(20, -15, 6, terrain))

  // Create roads
  const roadPairs = [
    { start: { x: -30, z: 0 }, end: { x: 30, z: 0 } },
    { start: { x: 0, z: -30 }, end: { x: 0, z: 30 } },
    { start: { x: -20, z: 20 }, end: { x: 20, z: -20 } }
  ]

  roadPairs.forEach((pair) => {
    infrastructure.add(
      createRoad(pair.start.x, pair.start.z, pair.end.x, pair.end.z)
    )
  })

  scene.add(infrastructure)

  return {
    group: infrastructure,
    buildings: buildingPositions,
    trees: treePositions,
    treeLODs,
    lakes: [
      { x: -25, z: -25, r: 8 },
      { x: 20, z: -15, r: 6 }
    ]
  }
}
