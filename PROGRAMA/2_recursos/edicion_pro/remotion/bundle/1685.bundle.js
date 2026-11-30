"use strict";
(Array.isArray(self["webpackChunkcinecaptions_pro_remotion"]) ? self["webpackChunkcinecaptions_pro_remotion"] : (self["webpackChunkcinecaptions_pro_remotion"] = [])).push([[1685],{

/***/ 8197
(__unused_webpack___webpack_module__, __webpack_exports__, __webpack_require__) {

/* harmony export */ __webpack_require__.d(__webpack_exports__, {
/* harmony export */   $j: () => (/* binding */ DEFAULT_BRIGHTNESS_AMOUNT),
/* harmony export */   FC: () => (/* binding */ assertOptionalFiniteNumber),
/* harmony export */   HQ: () => (/* binding */ colorAmountSchema),
/* harmony export */   J: () => (/* binding */ brightnessAmountSchema),
/* harmony export */   Oj: () => (/* binding */ clampColorChannel),
/* harmony export */   PQ: () => (/* binding */ DEFAULT_AMOUNT),
/* harmony export */   XP: () => (/* binding */ validateNonNegative),
/* harmony export */   Xb: () => (/* binding */ hueDegreesSchema),
/* harmony export */   cz: () => (/* binding */ validateSignedUnitInterval),
/* harmony export */   n7: () => (/* binding */ DEFAULT_HUE_DEGREES),
/* harmony export */   y0: () => (/* binding */ colorMultiplierSchema),
/* harmony export */   yk: () => (/* binding */ validateUnitInterval),
/* harmony export */   zp: () => (/* binding */ parseColorRgba)
/* harmony export */ });
/* harmony import */ var _index_4fvp93ps_mjs__WEBPACK_IMPORTED_MODULE_0__ = __webpack_require__(4075);


// src/color-utils.ts
var DEFAULT_AMOUNT = 1;
var DEFAULT_BRIGHTNESS_AMOUNT = 0;
var DEFAULT_HUE_DEGREES = 0;
var colorAmountSchema = {
  type: "number",
  min: 0,
  max: 1,
  step: 0.01,
  default: DEFAULT_AMOUNT,
  description: "Amount",
  hiddenFromList: false
};
var colorMultiplierSchema = {
  type: "number",
  min: 0,
  step: 0.01,
  default: DEFAULT_AMOUNT,
  description: "Amount",
  hiddenFromList: false
};
var brightnessAmountSchema = {
  type: "number",
  min: -1,
  max: 1,
  step: 0.01,
  default: DEFAULT_BRIGHTNESS_AMOUNT,
  description: "Amount",
  hiddenFromList: false
};
var hueDegreesSchema = {
  type: "rotation-degrees",
  step: 1,
  default: DEFAULT_HUE_DEGREES,
  description: "Degrees"
};
var assertOptionalFiniteNumber = (value, name) => {
  if (value === undefined) {
    return;
  }
  ;(0,_index_4fvp93ps_mjs__WEBPACK_IMPORTED_MODULE_0__/* .assertRequiredFiniteNumber */ .c1)(value, name);
};
var validateUnitInterval = (value, name) => {
  if (value < 0) {
    throw new TypeError(`"${name}" must be >= 0, but got ${JSON.stringify(value)}`);
  }
  if (value > 1) {
    throw new TypeError(`"${name}" must be <= 1, but got ${JSON.stringify(value)}`);
  }
};
var validateNonNegative = (value, name) => {
  if (value < 0) {
    throw new TypeError(`"${name}" must be >= 0, but got ${JSON.stringify(value)}`);
  }
};
var validateSignedUnitInterval = (value, name) => {
  if (value < -1) {
    throw new TypeError(`"${name}" must be >= -1, but got ${JSON.stringify(value)}`);
  }
  if (value > 1) {
    throw new TypeError(`"${name}" must be <= 1, but got ${JSON.stringify(value)}`);
  }
};
var clampColorChannel = (value) => {
  return Math.max(0, Math.min(255, value));
};
var parseColorRgba = (ctx, color) => {
  ctx.clearRect(0, 0, 1, 1);
  ctx.fillStyle = color;
  ctx.fillRect(0, 0, 1, 1);
  const { data } = ctx.getImageData(0, 0, 1, 1);
  return [data[0], data[1], data[2], data[3]];
};




/***/ },

/***/ 1685
(__unused_webpack___webpack_module__, __webpack_exports__, __webpack_require__) {

__webpack_require__.r(__webpack_exports__);
/* harmony export */ __webpack_require__.d(__webpack_exports__, {
/* harmony export */   uvTranslate: () => (/* binding */ uvTranslate),
/* harmony export */   xyTranslate: () => (/* binding */ xyTranslate)
/* harmony export */ });
/* harmony import */ var _index_8p04sssx_mjs__WEBPACK_IMPORTED_MODULE_0__ = __webpack_require__(6359);
/* harmony import */ var _index_jax6y7mf_mjs__WEBPACK_IMPORTED_MODULE_1__ = __webpack_require__(2640);
/* harmony import */ var _index_hhhd67tt_mjs__WEBPACK_IMPORTED_MODULE_2__ = __webpack_require__(229);
/* harmony import */ var _index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__ = __webpack_require__(8197);
/* harmony import */ var _index_4fvp93ps_mjs__WEBPACK_IMPORTED_MODULE_4__ = __webpack_require__(4075);
/* harmony import */ var remotion__WEBPACK_IMPORTED_MODULE_5__ = __webpack_require__(3947);






// src/translate/index.ts

var { createEffect } = remotion__WEBPACK_IMPORTED_MODULE_5__.Internals;
var xyTranslateSchema = {
  x: {
    type: "number",
    step: 1,
    default: 0,
    description: "X",
    hiddenFromList: false
  },
  y: {
    type: "number",
    step: 1,
    default: 0,
    description: "Y",
    hiddenFromList: false
  }
};
var uvTranslateSchema = {
  u: {
    type: "number",
    step: 0.01,
    default: 0,
    description: "U",
    hiddenFromList: false
  },
  v: {
    type: "number",
    step: 0.01,
    default: 0,
    description: "V",
    hiddenFromList: false
  }
};
var resolveXyTranslate = (params) => ({
  x: params.x ?? 0,
  y: params.y ?? 0
});
var resolveUvTranslate = (params) => ({
  u: params.u ?? 0,
  v: params.v ?? 0
});
var validateXyTranslateParams = (params) => {
  (0,_index_4fvp93ps_mjs__WEBPACK_IMPORTED_MODULE_4__/* .assertEffectParamsObject */ .db)(params, "xyTranslate");
  (0,_index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .assertOptionalFiniteNumber */ .FC)(params.x, "x");
  (0,_index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .assertOptionalFiniteNumber */ .FC)(params.y, "y");
};
var validateUvTranslateParams = (params) => {
  (0,_index_4fvp93ps_mjs__WEBPACK_IMPORTED_MODULE_4__/* .assertEffectParamsObject */ .db)(params, "uvTranslate");
  (0,_index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .assertOptionalFiniteNumber */ .FC)(params.u, "u");
  (0,_index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .assertOptionalFiniteNumber */ .FC)(params.v, "v");
};
var applyTranslate = ({
  source,
  target,
  width,
  height,
  x,
  y
}) => {
  const ctx = target.getContext("2d");
  if (!ctx) {
    throw new Error("Failed to acquire 2D context for translate effect. The canvas may have been assigned a different context type.");
  }
  ctx.clearRect(0, 0, width, height);
  ctx.drawImage(source, x, y, width, height);
};
var xyTranslate = createEffect({
  type: "dev.remotion.effects.xyTranslate",
  label: "xyTranslate()",
  documentationLink: "https://www.remotion.dev/docs/effects/xy-translate",
  calculateKey: (params) => {
    const r = resolveXyTranslate(params);
    return `xy-translate-${r.x}-${r.y}`;
  },
  implementations: {
    ...(0,_index_hhhd67tt_mjs__WEBPACK_IMPORTED_MODULE_2__/* .createRectTransformImplementations */ .y)("xyTranslate", (params, width, height) => {
      const r = resolveXyTranslate(params);
      return { x: r.x, y: r.y, width, height };
    }),
    "2d": remotion__WEBPACK_IMPORTED_MODULE_5__.Internals.createEffectImplementation({
      setup: () => null,
      apply: ({ source, target, width, height, params }) => {
        const r = resolveXyTranslate(params);
        applyTranslate({
          source,
          target,
          width,
          height,
          x: r.x,
          y: r.y
        });
      },
      cleanup: () => {
        return;
      }
    })
  },
  schema: xyTranslateSchema,
  validateParams: validateXyTranslateParams
});
var uvTranslate = createEffect({
  type: "dev.remotion.effects.uvTranslate",
  label: "uvTranslate()",
  documentationLink: "https://www.remotion.dev/docs/effects/uv-translate",
  calculateKey: (params) => {
    const r = resolveUvTranslate(params);
    return `uv-translate-${r.u}-${r.v}`;
  },
  implementations: {
    ...(0,_index_hhhd67tt_mjs__WEBPACK_IMPORTED_MODULE_2__/* .createRectTransformImplementations */ .y)("uvTranslate", (params, width, height) => {
      const r = resolveUvTranslate(params);
      return { x: r.u * width, y: r.v * height, width, height };
    }),
    "2d": remotion__WEBPACK_IMPORTED_MODULE_5__.Internals.createEffectImplementation({
      setup: () => null,
      apply: ({ source, target, width, height, params }) => {
        const r = resolveUvTranslate(params);
        applyTranslate({
          source,
          target,
          width,
          height,
          x: r.u * width,
          y: r.v * height
        });
      },
      cleanup: () => {
        return;
      }
    })
  },
  schema: uvTranslateSchema,
  validateParams: validateUvTranslateParams
});



/***/ }

}]);
//# sourceMappingURL=1685.bundle.js.map