import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { operators } from './catalog'
import { operatorAtlasManifest, operatorAvatarStyle } from './operatorAtlas'

function sourceDigest(names: string[]): string {
  const digest = createHash('sha256')
  for (const name of names) {
    digest.update(name, 'utf8')
    digest.update(Uint8Array.of(0))
    digest.update(readFileSync(new URL(`../assets/images/source/operators/${encodeURIComponent(name)}.png`, import.meta.url)))
  }
  return digest.digest('hex')
}

describe('operator atlas', () => {
  it('contains every CSV operator in the same order and no extra entries', () => {
    const names = operators.map((operator) => operator.name)
    expect(Object.keys(operatorAtlasManifest.operators)).toEqual(names)
  })

  it('matches the current ordered source images', () => {
    const names = operators.map((operator) => operator.name)
    expect(sourceDigest(names)).toBe(operatorAtlasManifest.source.sha256)
  })

  it('matches the committed WebP file', () => {
    const atlas = readFileSync(new URL('../assets/images/generated/operator-atlas.webp', import.meta.url))
    expect(createHash('sha256').update(atlas).digest('hex')).toBe(operatorAtlasManifest.atlas.sha256)
  })

  it('uses valid fixed-grid coordinates', () => {
    const { atlas, operators: entries, tile } = operatorAtlasManifest
    expect(tile.columns).toBe(12)
    expect(tile.width).toBe(180)
    expect(tile.height).toBe(180)
    expect(tile.extrusion).toBe(2)

    for (const entry of Object.values(entries)) {
      expect(entry.x).toBe(entry.column * (tile.width + tile.extrusion * 2) + tile.extrusion)
      expect(entry.y).toBe(entry.row * (tile.height + tile.extrusion * 2) + tile.extrusion)
      expect(entry.x + tile.width).toBeLessThanOrEqual(atlas.width)
      expect(entry.y + tile.height).toBeLessThanOrEqual(atlas.height)
    }
  })

  it('scales atlas coordinates to the requested display size', () => {
    const firstName = operators[0].name
    expect(operatorAvatarStyle(firstName, 58)).toMatchObject({
      width: '58px',
      height: '58px',
    })
    expect(operatorAvatarStyle('不存在', 58)).toBeUndefined()
  })
})
