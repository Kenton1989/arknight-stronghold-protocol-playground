import manifestJson from '../assets/images/generated/operator-atlas.json'

export interface OperatorAtlasEntry {
  row: number
  column: number
  x: number
  y: number
}

export interface OperatorAtlasManifest {
  version: number
  source: {
    csv: string
    directory: string
    sha256: string
  }
  atlas: {
    file: string
    format: string
    lossless: boolean
    sha256: string
    width: number
    height: number
  }
  tile: {
    width: number
    height: number
    extrusion: number
    columns: number
    rows: number
  }
  operators: Record<string, OperatorAtlasEntry>
}

export const operatorAtlasManifest = manifestJson as OperatorAtlasManifest

export function operatorAvatarStyle(name: string, size: number): Record<string, string> | undefined {
  const entry = operatorAtlasManifest.operators[name]
  if (!entry) return undefined

  const scale = size / operatorAtlasManifest.tile.width
  return {
    width: `${size}px`,
    height: `${size}px`,
    backgroundSize: `${operatorAtlasManifest.atlas.width * scale}px ${operatorAtlasManifest.atlas.height * scale}px`,
    backgroundPosition: `${-entry.x * scale}px ${-entry.y * scale}px`,
  }
}
