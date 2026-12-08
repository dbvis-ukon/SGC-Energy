import {Color} from "@deck.gl/core";
import {TypedArray} from "d3";
import {SurfaceKind} from "../../../api-handler/backend-data-types.ts";

// Geometry Types
export type Coord = [number, number];
export type LineCoords = Coord[]        // Array of coords in sequence to create a path
export type PolygonCoords = Coord[][]   // Array of Arrays of coords: [[outer...], [hole1...], [hole2...]]
export type Coord3D = [number, number, number];

type GenericMapFeatureType = {
    id: string,
    color: Color, // [number, number, number] | [number, number, number, number]
}

export type MapPointFeatureType = GenericMapFeatureType & {
    kind: "point";
    geometry: Coord;
    radius: number;
    lineWidth: number;
    lineColor: Color;
}

export type MapPathFeatureType = GenericMapFeatureType & {
    kind: "path";
    geometry: LineCoords;
    width: number;
}


export type MapPolygonFeatureType = GenericMapFeatureType & {
    kind: "polygon";
    geometry: PolygonCoords;
    lineWidth: number;
    lineColor: Color;
    extrusionHeight: number;
}

export type CustomMeshAttribute = {
    value: TypedArray // these should only ever be Cartesian 3D coordinates
    size: number // therefore this is always just 3
}
//luma.gl compatible attribute descriptors Can be mapped to any WebGL framework

export type MeshAttributes = {
    POSITION: CustomMeshAttribute
}//normally Record<string, CustomMeshAttribute>, but we keep to what is ultimately necessary for better type safety


export type CustomMeshType = {
    attributes: MeshAttributes
    indices: CustomMeshAttribute
}

export type MeshAccumulator = {
    positions: number[];
    indices: number[];
};

export type MapSimpleMeshData = {
    kind: "simple-mesh";
    combinedMesh: CustomMeshType; // all feature meshes combined
    combinedPosition: Coord3D // common midpoint for the combined mesh
    color: Color;
}

export type CombinedMeshLookup = Record<SurfaceKind, MapSimpleMeshData>


export type MapInstancedMeshFeatureType = {
    id: string,
    position: Coord3D,
    orientation?: Coord3D, // no Quaternions here!
    color: Color,
}

export type MapInstancedMeshData = {
    kind: "instanced-mesh";
    mesh: CustomMeshType
    features: MapInstancedMeshFeatureType[]
}


