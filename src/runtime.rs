//! Pure rules for Create Deco: the vanilla-material support recipes, the
//! red-brick stonecutting variants and the parent-surface refusal table. No
//! game types here — the content recipes in `data/createdeco/recipe/` carry
//! these exact shapes, and the unit tests pin them so the JSON and the rule
//! cannot drift apart.

/// A landed support metal: its vanilla ingredient and its output block id.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Metal {
    Iron,
    Copper,
}

impl Metal {
    /// The plain vanilla item the jar recipe names (no tag, no Create item).
    #[must_use]
    pub const fn ingredient(self) -> &'static str {
        match self {
            Metal::Iron => "minecraft:iron_ingot",
            Metal::Copper => "minecraft:copper_ingot",
        }
    }

    /// The block the recipe produces, in this port's namespace.
    #[must_use]
    pub const fn output(self) -> &'static str {
        match self {
            Metal::Iron => "createdeco:iron_support",
            Metal::Copper => "createdeco:copper_support",
        }
    }
}

/// The result of one successful craft, with the exact counts the in-game
/// leg asserts: what came out, and how many ingredients the grid consumed.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct CraftOutcome {
    pub output: &'static str,
    pub count: u32,
    pub consumed: u32,
}

/// Why a craft was refused. Every variant names the slot or surface it hit,
/// so a refusal is a precise sentence, not a silent empty grid.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CraftError {
    MissingIngredient {
        slot: usize,
    },
    WrongIngredient {
        slot: usize,
        found: &'static str,
    },
    UnexpectedItem {
        slot: usize,
        found: &'static str,
    },
    ParentBound {
        recipe: &'static str,
        surface: &'static str,
    },
    WrongShape {
        offered: &'static str,
        asked: &'static str,
    },
    UnknownRecipe {
        recipe: &'static str,
    },
}

impl core::fmt::Display for CraftError {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        match self {
            CraftError::MissingIngredient { slot } => {
                write!(f, "missing ingredient at grid slot {slot}")
            }
            CraftError::WrongIngredient { slot, found } => {
                write!(f, "wrong ingredient {found} at grid slot {slot}")
            }
            CraftError::UnexpectedItem { slot, found } => {
                write!(f, "unexpected item {found} at grid slot {slot}")
            }
            CraftError::ParentBound { recipe, surface } => {
                write!(f, "{recipe} blocked(parent-surface: {surface})")
            }
            CraftError::WrongShape { offered, asked } => {
                write!(f, "cannot cut {asked} from {offered}")
            }
            CraftError::UnknownRecipe { recipe } => write!(f, "unknown recipe {recipe}"),
        }
    }
}

impl std::error::Error for CraftError {}

/// The 3x3 cells of the jar's hollow-plus pattern, row-major:
/// `" b " / "b b" / " b "` — the four edge-midpoint cells, centre empty.
pub const PLUS_CELLS: [usize; 4] = [1, 3, 5, 7];

/// The `create_reborn:` surface a parent-bound recipe needs, or `None` when
/// the recipe is landed in slice 1. Upstream names `create:` items; our
/// parent port is `create_reborn` and has landed none of them yet (slice 1:
/// creative_motor, shaft, cogwheel only), so each entry is a precise block.
#[must_use]
pub fn parent_bound_surface(recipe: &str) -> Option<&'static str> {
    match recipe {
        "zinc_support" => Some("create_reborn:zinc_ingot"),
        "brass_support" => Some("create_reborn:brass_ingot"),
        "andesite_support" => Some("create_reborn:andesite_alloy"),
        "industrial_iron_support" => Some("create_reborn:industrial_iron_block"),
        "iron_sheet_metal" => Some("create_reborn:iron_sheet"),
        _ => None,
    }
}

/// A red-brick building variant the jar cuts from a full vanilla brick block
/// at a stonecutter: one input block in, one decorative block out.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum RedBrick {
    Corner,
    Long,
    Short,
    Tiled,
}

impl RedBrick {
    /// Every carried variant, in the jar's recipe-name order.
    pub const ALL: [Self; 4] = [Self::Corner, Self::Long, Self::Short, Self::Tiled];

    /// Its position in [`RedBrick::ALL`].
    #[must_use]
    pub const fn index(self) -> usize {
        match self {
            RedBrick::Corner => 0,
            RedBrick::Long => 1,
            RedBrick::Short => 2,
            RedBrick::Tiled => 3,
        }
    }

    /// The block-id stem this variant registers under (`corner_red_bricks`).
    #[must_use]
    pub const fn stem(self) -> &'static str {
        match self {
            RedBrick::Corner => "corner_red_bricks",
            RedBrick::Long => "long_red_bricks",
            RedBrick::Short => "short_red_bricks",
            RedBrick::Tiled => "tiled_red_bricks",
        }
    }

    /// The upstream recipe file stem this variant is cut by.
    #[must_use]
    pub const fn recipe(self) -> &'static str {
        match self {
            RedBrick::Corner => "corner_red_bricks_from_bricks_stonecutting",
            RedBrick::Long => "long_red_bricks_from_bricks_stonecutting",
            RedBrick::Short => "short_red_bricks_from_bricks_stonecutting",
            RedBrick::Tiled => "tiled_red_bricks_from_bricks_stonecutting",
        }
    }

    /// The block this variant registers, in this port's namespace.
    #[must_use]
    pub const fn output(self) -> &'static str {
        match self {
            RedBrick::Corner => "createdeco:corner_red_bricks",
            RedBrick::Long => "createdeco:long_red_bricks",
            RedBrick::Short => "createdeco:short_red_bricks",
            RedBrick::Tiled => "createdeco:tiled_red_bricks",
        }
    }
}

/// The one full-block input every carried base red-brick stonecutting recipe
/// takes.
pub const RED_BRICK_INPUT: &str = "minecraft:bricks";

/// A red-brick building shape: the form independent of the brick pattern.
/// The jar ships all three for every red-brick variant, and a stonecutter
/// cuts a full brick block into two slabs but only one stairs or wall.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Shape {
    Slab,
    Stairs,
    Wall,
}

impl Shape {
    /// Every carried shape.
    pub const ALL: [Self; 3] = [Self::Slab, Self::Stairs, Self::Wall];

    /// Its position in [`Shape::ALL`].
    #[must_use]
    pub const fn index(self) -> usize {
        match self {
            Shape::Slab => 0,
            Shape::Stairs => 1,
            Shape::Wall => 2,
        }
    }

    /// The block-id suffix this shape registers under.
    #[must_use]
    pub const fn suffix(self) -> &'static str {
        match self {
            Shape::Slab => "slab",
            Shape::Stairs => "stairs",
            Shape::Wall => "wall",
        }
    }

    /// How many items one full brick block cuts into for this shape: a block
    /// is two slabs, but one stairs or one wall.
    #[must_use]
    pub const fn count(self) -> u32 {
        match self {
            Shape::Slab => 2,
            Shape::Stairs | Shape::Wall => 1,
        }
    }

    /// The cracked-brick block this shape registers under.
    #[must_use]
    pub const fn cracked_output(self) -> &'static str {
        match self {
            Shape::Slab => "createdeco:cracked_red_brick_slab",
            Shape::Stairs => "createdeco:cracked_red_brick_stairs",
            Shape::Wall => "createdeco:cracked_red_brick_wall",
        }
    }

    /// The jar's recipe stem for cutting this shape from cracked bricks
    /// (`cracked_red_brick_slab`).
    #[must_use]
    pub const fn cracked_stem(self) -> &'static str {
        match self {
            Shape::Slab => "cracked_red_brick_slab",
            Shape::Stairs => "cracked_red_brick_stairs",
            Shape::Wall => "cracked_red_brick_wall",
        }
    }
}

/// One carried derived block: a brick pattern in one building shape.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct BrickShape {
    pub variant: RedBrick,
    pub shape: Shape,
}

impl BrickShape {
    /// Every carried derived block, variant-major then shape, the order
    /// [`BrickShape::index`] counts in.
    pub const ALL: [Self; 12] = [
        Self::new(RedBrick::Corner, Shape::Slab),
        Self::new(RedBrick::Corner, Shape::Stairs),
        Self::new(RedBrick::Corner, Shape::Wall),
        Self::new(RedBrick::Long, Shape::Slab),
        Self::new(RedBrick::Long, Shape::Stairs),
        Self::new(RedBrick::Long, Shape::Wall),
        Self::new(RedBrick::Short, Shape::Slab),
        Self::new(RedBrick::Short, Shape::Stairs),
        Self::new(RedBrick::Short, Shape::Wall),
        Self::new(RedBrick::Tiled, Shape::Slab),
        Self::new(RedBrick::Tiled, Shape::Stairs),
        Self::new(RedBrick::Tiled, Shape::Wall),
    ];

    /// One derived block: a brick pattern in a building shape.
    #[must_use]
    pub const fn new(variant: RedBrick, shape: Shape) -> Self {
        Self { variant, shape }
    }

    /// Its position in [`BrickShape::ALL`].
    #[must_use]
    pub const fn index(self) -> usize {
        self.variant.index() * Shape::ALL.len() + self.shape.index()
    }

    /// The block this shape registers, in this port's namespace.
    #[must_use]
    pub const fn output(self) -> &'static str {
        match (self.variant, self.shape) {
            (RedBrick::Corner, Shape::Slab) => "createdeco:corner_red_brick_slab",
            (RedBrick::Corner, Shape::Stairs) => "createdeco:corner_red_brick_stairs",
            (RedBrick::Corner, Shape::Wall) => "createdeco:corner_red_brick_wall",
            (RedBrick::Long, Shape::Slab) => "createdeco:long_red_brick_slab",
            (RedBrick::Long, Shape::Stairs) => "createdeco:long_red_brick_stairs",
            (RedBrick::Long, Shape::Wall) => "createdeco:long_red_brick_wall",
            (RedBrick::Short, Shape::Slab) => "createdeco:short_red_brick_slab",
            (RedBrick::Short, Shape::Stairs) => "createdeco:short_red_brick_stairs",
            (RedBrick::Short, Shape::Wall) => "createdeco:short_red_brick_wall",
            (RedBrick::Tiled, Shape::Slab) => "createdeco:tiled_red_brick_slab",
            (RedBrick::Tiled, Shape::Stairs) => "createdeco:tiled_red_brick_stairs",
            (RedBrick::Tiled, Shape::Wall) => "createdeco:tiled_red_brick_wall",
        }
    }

    /// The recipe-name stem the jar uses for this block (`corner_red_brick_slab`).
    #[must_use]
    pub const fn stem(self) -> &'static str {
        match (self.variant, self.shape) {
            (RedBrick::Corner, Shape::Slab) => "corner_red_brick_slab",
            (RedBrick::Corner, Shape::Stairs) => "corner_red_brick_stairs",
            (RedBrick::Corner, Shape::Wall) => "corner_red_brick_wall",
            (RedBrick::Long, Shape::Slab) => "long_red_brick_slab",
            (RedBrick::Long, Shape::Stairs) => "long_red_brick_stairs",
            (RedBrick::Long, Shape::Wall) => "long_red_brick_wall",
            (RedBrick::Short, Shape::Slab) => "short_red_brick_slab",
            (RedBrick::Short, Shape::Stairs) => "short_red_brick_stairs",
            (RedBrick::Short, Shape::Wall) => "short_red_brick_wall",
            (RedBrick::Tiled, Shape::Slab) => "tiled_red_brick_slab",
            (RedBrick::Tiled, Shape::Stairs) => "tiled_red_brick_stairs",
            (RedBrick::Tiled, Shape::Wall) => "tiled_red_brick_wall",
        }
    }
}

/// A carried stonecutter input in the red-brick set: a full brick block cuts
/// every shape, and an already-derived block cuts only its own shape.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CutSource {
    /// The vanilla brick block the base variants are cut from.
    VanillaBricks,
    /// One carried full brick block (corner/long/short/tiled).
    Base(RedBrick),
    /// One carried derived block (a slab, stairs or wall).
    Shape(BrickShape),
}

impl CutSource {
    /// The input block id this source names.
    #[must_use]
    pub fn id(self) -> &'static str {
        match self {
            CutSource::VanillaBricks => RED_BRICK_INPUT,
            CutSource::Base(variant) => variant.output(),
            CutSource::Shape(shape) => shape.output(),
        }
    }

    /// The recipe-name stem the jar uses for this input.
    #[must_use]
    pub fn stem(self) -> &'static str {
        match self {
            CutSource::VanillaBricks => "bricks",
            CutSource::Base(variant) => variant.stem(),
            CutSource::Shape(shape) => shape.stem(),
        }
    }
}

/// Cuts one carried derived shape from a carried source. A full block yields
/// the shape's own count; a shape only re-cuts to a sibling of its own kind,
/// one for one, and never to itself (the jar ships no self recipe).
pub fn cut(source: CutSource, output: BrickShape) -> Result<CraftOutcome, CraftError> {
    let count = match source {
        CutSource::Shape(from) => {
            if from.shape != output.shape {
                return Err(CraftError::WrongShape {
                    offered: from.shape.suffix(),
                    asked: output.shape.suffix(),
                });
            }
            if from == output {
                return Err(CraftError::UnknownRecipe {
                    recipe: output.stem(),
                });
            }
            1
        }
        CutSource::Base(_) | CutSource::VanillaBricks => output.shape.count(),
    };
    Ok(CraftOutcome {
        output: output.output(),
        count,
        consumed: 1,
    })
}

/// The jar's recipe id for cutting `output` from `source`, e.g.
/// `corner_red_brick_slab_from_long_red_bricks_stonecutting`.
#[must_use]
pub fn recipe_id(output: BrickShape, source: CutSource) -> String {
    format!("{}_from_{}_stonecutting", output.stem(), source.stem())
}

/// Cuts one red-brick variant from a stonecutter input. Only the vanilla brick
/// block is carried, so every other input refuses naming what was offered
/// (the in-game control with `minecraft:stone` asserts exactly that refusal).
pub fn stonecut(input: &'static str, variant: RedBrick) -> Result<CraftOutcome, CraftError> {
    if input != RED_BRICK_INPUT {
        return Err(CraftError::WrongIngredient {
            slot: 600,
            found: input,
        });
    }
    Ok(CraftOutcome {
        output: variant.output(),
        count: 1,
        consumed: 1,
    })
}

/// A cooking station the jar ships cracked-brick recipes for.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CookKind {
    /// The furnace (`minecraft:smelting`, 200 ticks).
    Smelting,
    /// The blast furnace (`minecraft:blasting`, 100 ticks).
    Blasting,
}

impl CookKind {
    /// Every carried cooking kind.
    pub const ALL: [Self; 2] = [Self::Smelting, Self::Blasting];

    /// The jar recipe-file suffix this kind is named by.
    #[must_use]
    pub const fn recipe_suffix(self) -> &'static str {
        match self {
            CookKind::Smelting => "smelting",
            CookKind::Blasting => "blasting",
        }
    }

    /// How many ticks the station takes for one cook.
    #[must_use]
    pub const fn ticks(self) -> u32 {
        match self {
            CookKind::Smelting => 200,
            CookKind::Blasting => 100,
        }
    }
}

/// The one carried cooking input: the vanilla bricks block.
pub const COOK_INPUT: &str = "minecraft:bricks";

/// The block both carried cooking recipes produce.
pub const CRACKED_RED_BRICKS: &str = "createdeco:cracked_red_bricks";

/// The result of one cooking operation, with the cook time the station takes.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct CookOutcome {
    pub output: &'static str,
    pub count: u32,
    pub consumed: u32,
    pub ticks: u32,
}

/// Cooks one carried input at the named station. Only the vanilla bricks
/// block is carried, so every other input refuses naming slot 300 (the
/// furnace menu's input slot in Horizon's container ids).
pub fn cook(input: &'static str, kind: CookKind) -> Result<CookOutcome, CraftError> {
    if input != COOK_INPUT {
        return Err(CraftError::WrongIngredient {
            slot: 300,
            found: input,
        });
    }
    Ok(CookOutcome {
        output: CRACKED_RED_BRICKS,
        count: 1,
        consumed: 1,
        ticks: kind.ticks(),
    })
}

/// The jar's recipe id for the carried cook at `kind`, e.g.
/// `cracked_red_bricks_from_bricks_smelting`.
#[must_use]
pub fn cook_recipe_id(kind: CookKind) -> String {
    format!("cracked_red_bricks_from_bricks_{}", kind.recipe_suffix())
}

/// Cuts one shape from the carried cracked red bricks block: a full block is
/// two slabs but one stairs or one wall. Only that block is carried, so any
/// other input refuses naming slot 600 (the stonecutter's input slot).
pub fn cut_cracked(input: &'static str, shape: Shape) -> Result<CraftOutcome, CraftError> {
    if input != CRACKED_RED_BRICKS {
        return Err(CraftError::WrongIngredient {
            slot: 600,
            found: input,
        });
    }
    Ok(CraftOutcome {
        output: shape.cracked_output(),
        count: shape.count(),
        consumed: 1,
    })
}

/// The jar's recipe id for cutting `shape` from the cracked red bricks block,
/// e.g. `cracked_red_brick_slab_from_cracked_red_bricks_stonecutting`.
#[must_use]
pub fn cracked_recipe_id(shape: Shape) -> String {
    let stem = shape.cracked_stem();
    format!("{stem}_from_cracked_red_bricks_stonecutting")
}

/// A cracked-brick shaped recipe the jar ships at a crafting table: three
/// bricks in a row make six slabs, six bricks in the staircase make four
/// stairs, and two rows of three make six walls.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CrackedCraft {
    Slab,
    Stairs,
    Wall,
}

impl CrackedCraft {
    /// Every carried shaped recipe.
    pub const ALL: [Self; 3] = [Self::Slab, Self::Stairs, Self::Wall];

    /// The shape this craft makes.
    #[must_use]
    pub const fn shape(self) -> Shape {
        match self {
            CrackedCraft::Slab => Shape::Slab,
            CrackedCraft::Stairs => Shape::Stairs,
            CrackedCraft::Wall => Shape::Wall,
        }
    }

    /// The jar pattern, row-major over the 3x3 grid: `true` where a cracked
    /// brick goes. A shaped recipe matches at any offset, so a slab is the same
    /// recipe in any row (the in-game leg places it in the bottom one).
    #[must_use]
    pub const fn pattern(self) -> [bool; 9] {
        match self {
            // XXX
            CrackedCraft::Slab => [true, true, true, false, false, false, false, false, false],
            // X..
            // XX.
            // XXX
            CrackedCraft::Stairs => [true, false, false, true, true, false, true, true, true],
            // XXX
            // XXX
            CrackedCraft::Wall => [true, true, true, true, true, true, false, false, false],
        }
    }

    /// The pattern's bounding box as (rows, columns).
    const fn bounds(self) -> (usize, usize) {
        match self {
            CrackedCraft::Slab => (1, 3),
            CrackedCraft::Stairs => (3, 3),
            CrackedCraft::Wall => (2, 3),
        }
    }

    /// How many shape blocks one craft yields (the jar's counts).
    #[must_use]
    pub const fn count(self) -> u32 {
        match self {
            CrackedCraft::Slab => 6,
            CrackedCraft::Stairs => 4,
            CrackedCraft::Wall => 6,
        }
    }

    /// How many cracked bricks the pattern consumes.
    #[must_use]
    pub const fn consumed(self) -> u32 {
        match self {
            CrackedCraft::Slab => 3,
            CrackedCraft::Stairs | CrackedCraft::Wall => 6,
        }
    }

    /// The jar recipe-file stem (`cracked_red_brick_slab`).
    #[must_use]
    pub const fn recipe(self) -> &'static str {
        self.shape().cracked_stem()
    }
}

/// The bounding box of a grid's non-empty cells as
/// (top row, left column, bottom row, right column).
fn occupied_bounds(grid: &[Option<&'static str>; 9]) -> Option<(usize, usize, usize, usize)> {
    let mut bounds: Option<(usize, usize, usize, usize)> = None;
    for (slot, cell) in grid.iter().enumerate() {
        if cell.is_none() {
            continue;
        }
        let (row, col) = (slot / 3, slot % 3);
        bounds = Some(match bounds {
            None => (row, col, row, col),
            Some((top, left, bottom, right)) => {
                (top.min(row), left.min(col), bottom.max(row), right.max(col))
            }
        });
    }
    bounds
}

/// Crafts one cracked-brick shape from a 3x3 grid exactly as the shaped recipe
/// matches it: the pattern may sit at any offset, every cell it covers must
/// hold a cracked brick and every other cell must be empty.
pub fn craft_cracked(
    craft: CrackedCraft,
    grid: &[Option<&'static str>; 9],
) -> Result<CraftOutcome, CraftError> {
    let pattern = craft.pattern();
    let (rows, cols) = craft.bounds();
    let Some((top, left, _, _)) = occupied_bounds(grid) else {
        let slot = pattern.iter().position(|&on| on).unwrap_or(0);
        return Err(CraftError::MissingIngredient { slot });
    };
    let mut missing = None;
    let mut wrong = None;
    let mut extra = None;
    for (slot, cell) in grid.iter().copied().enumerate() {
        let (row, col) = (slot / 3, slot % 3);
        let in_pattern = row >= top
            && row < top + rows
            && col >= left
            && col < left + cols
            && pattern[(row - top) * cols + (col - left)];
        match (in_pattern, cell) {
            (true, None) => missing = missing.or(Some(slot)),
            (true, Some(item)) if item != CRACKED_RED_BRICKS => {
                wrong = wrong.or(Some((slot, item)));
            }
            (true, Some(_)) => {}
            (false, Some(item)) => extra = extra.or(Some((slot, item))),
            (false, None) => {}
        }
    }
    if let Some((slot, found)) = wrong {
        return Err(CraftError::WrongIngredient { slot, found });
    }
    if let Some(slot) = missing {
        return Err(CraftError::MissingIngredient { slot });
    }
    if let Some((slot, found)) = extra {
        return Err(CraftError::UnexpectedItem { slot, found });
    }
    Ok(CraftOutcome {
        output: craft.shape().cracked_output(),
        count: craft.count(),
        consumed: craft.consumed(),
    })
}

/// Crafts one landed support from a 3x3 grid (row-major `Option`s). The five
/// plus cells must hold the metal's vanilla ingredient and every other cell
/// must be empty — exactly the jar shape, so an extra item anywhere refuses.
pub fn craft(metal: Metal, grid: &[Option<&'static str>; 9]) -> Result<CraftOutcome, CraftError> {
    let want = metal.ingredient(); // four cells, four ingots consumed
    for (slot, &found) in grid.iter().enumerate() {
        if PLUS_CELLS.contains(&slot) {
            match found {
                None => return Err(CraftError::MissingIngredient { slot }),
                Some(item) if item == want => {}
                Some(item) => {
                    return Err(CraftError::WrongIngredient { slot, found: item });
                }
            }
        } else if let Some(item) = found {
            return Err(CraftError::UnexpectedItem { slot, found: item });
        }
    }
    Ok(CraftOutcome {
        output: metal.output(),
        count: 4,
        consumed: 4,
    })
}

/// Crafts by upstream recipe id. Landed ids craft; parent-bound ids refuse
/// naming their missing `create_reborn:` surface; anything else refuses by
/// name. Recipe ids are the caller's `&'static str` table keys.
pub fn craft_by_id(
    recipe: &'static str,
    grid: &[Option<&'static str>; 9],
) -> Result<CraftOutcome, CraftError> {
    match recipe {
        "iron_support" => craft(Metal::Iron, grid),
        "copper_support" => craft(Metal::Copper, grid),
        _ => match parent_bound_surface(recipe) {
            Some(surface) => Err(CraftError::ParentBound { recipe, surface }),
            None => Err(CraftError::UnknownRecipe { recipe }),
        },
    }
}

/// A carried locked door: a vanilla door re-keyed with one redstone torch.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum DoorLock {
    /// The copper door, the only jar sibling whose door is vanilla.
    Copper,
}

impl DoorLock {
    /// Every carried locked door.
    pub const ALL: [Self; 1] = [Self::Copper];

    /// The vanilla door the recipe takes.
    #[must_use]
    pub const fn door(self) -> &'static str {
        match self {
            DoorLock::Copper => "minecraft:copper_door",
        }
    }

    /// The redstone torch the recipe takes.
    #[must_use]
    pub const fn torch(self) -> &'static str {
        match self {
            DoorLock::Copper => "minecraft:redstone_torch",
        }
    }

    /// The block this recipe produces, in this port's namespace.
    #[must_use]
    pub const fn output(self) -> &'static str {
        match self {
            DoorLock::Copper => "createdeco:locked_copper_door",
        }
    }

    /// The jar recipe-file stem (`locked_copper_door`).
    #[must_use]
    pub const fn recipe(self) -> &'static str {
        match self {
            DoorLock::Copper => "locked_copper_door",
        }
    }
}

/// Locks one carried door: exactly its vanilla door and one redstone torch in
/// any two grid cells, nothing else. One door plus one torch makes one locked
/// door and consumes both.
pub fn lock_door(
    lock: DoorLock,
    grid: &[Option<&'static str>; 9],
) -> Result<CraftOutcome, CraftError> {
    let (mut door, mut torch, mut first_empty) = (None, None, None);
    for (slot, cell) in grid.iter().copied().enumerate() {
        let Some(item) = cell else {
            first_empty.get_or_insert(slot);
            continue;
        };
        if item == lock.door() {
            if door.is_some() {
                return Err(CraftError::UnexpectedItem { slot, found: item });
            }
            door = Some(slot);
        } else if item == lock.torch() {
            if torch.is_some() {
                return Err(CraftError::UnexpectedItem { slot, found: item });
            }
            torch = Some(slot);
        } else {
            return Err(CraftError::WrongIngredient { slot, found: item });
        }
    }
    if door.is_none() || torch.is_none() {
        return Err(CraftError::MissingIngredient {
            slot: first_empty.unwrap_or(0),
        });
    }
    Ok(CraftOutcome {
        output: lock.output(),
        count: 1,
        consumed: 2,
    })
}

/// The one netherite ingot the jar's nugget recipe takes.
pub const NETHERITE_INGOT: &str = "minecraft:netherite_ingot";

/// The nugget item that recipe produces, in this port's namespace.
pub const NETHERITE_NUGGET: &str = "createdeco:netherite_nugget";

/// A shapeless crafting recipe the jar ships: one ingredient anywhere in the
/// grid, a fixed result. Shapeless matching ignores position, so the in-game
/// cell is only one witness of "any cell".
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ShapelessCraft {
    /// One netherite ingot breaks into nine netherite nuggets.
    NetheriteNugget,
}

impl ShapelessCraft {
    /// Every carried shapeless recipe.
    pub const ALL: [Self; 1] = [Self::NetheriteNugget];

    /// The one ingredient the grid must hold.
    #[must_use]
    pub const fn ingredient(self) -> &'static str {
        match self {
            ShapelessCraft::NetheriteNugget => NETHERITE_INGOT,
        }
    }

    /// The item the recipe produces.
    #[must_use]
    pub const fn output(self) -> &'static str {
        match self {
            ShapelessCraft::NetheriteNugget => NETHERITE_NUGGET,
        }
    }

    /// How many items one craft yields.
    #[must_use]
    pub const fn count(self) -> u32 {
        match self {
            ShapelessCraft::NetheriteNugget => 9,
        }
    }

    /// The jar recipe-file stem (`netherite_nugget_from_netherite_ingot`).
    #[must_use]
    pub const fn recipe(self) -> &'static str {
        match self {
            ShapelessCraft::NetheriteNugget => "netherite_nugget_from_netherite_ingot",
        }
    }
}

/// Crafts a carried shapeless recipe: exactly the listed ingredient, once,
/// anywhere in the grid, and nothing else. Extra items refuse naming the
/// first extra cell, a wrong single item names its own, an empty grid misses.
pub fn craft_shapeless(
    craft: ShapelessCraft,
    grid: &[Option<&'static str>; 9],
) -> Result<CraftOutcome, CraftError> {
    let want = craft.ingredient();
    let mut cells = grid
        .iter()
        .copied()
        .enumerate()
        .filter_map(|(slot, cell)| cell.map(|item| (slot, item)));
    let Some((slot, item)) = cells.next() else {
        return Err(CraftError::MissingIngredient { slot: 0 });
    };
    if item != want {
        return Err(CraftError::WrongIngredient { slot, found: item });
    }
    if let Some((slot, found)) = cells.next() {
        return Err(CraftError::UnexpectedItem { slot, found });
    }
    Ok(CraftOutcome {
        output: craft.output(),
        count: craft.count(),
        consumed: 1,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn plus_grid(ingredient: &str) -> [Option<&str>; 9] {
        // Jar pattern " b " / "b b" / " b " in a 3x3 grid (row-major):
        // cells 1, 3, 5, 7 hold the ingredient; the centre (4) and the
        // corners stay empty — four ingots in, four supports out.
        let mut grid: [Option<&str>; 9] = [None; 9];
        for slot in [1usize, 3, 5, 7] {
            grid[slot] = Some(ingredient);
        }
        grid
    }

    fn pattern_grid(craft: CrackedCraft) -> [Option<&'static str>; 9] {
        let mut grid: [Option<&'static str>; 9] = [None; 9];
        for (slot, on) in craft.pattern().iter().enumerate() {
            if *on {
                grid[slot] = Some(CRACKED_RED_BRICKS);
            }
        }
        grid
    }

    #[test]
    fn iron_support_crafts_four_from_four_iron_ingots_in_the_plus_pattern() {
        let got = craft_by_id("iron_support", &plus_grid("minecraft:iron_ingot"))
            .expect("exact jar grid must craft");
        assert_eq!(got.output, "createdeco:iron_support");
        assert_eq!(got.count, 4);
        assert_eq!(got.consumed, 4);
    }

    #[test]
    fn copper_support_crafts_four_from_four_copper_ingots() {
        let got = craft_by_id("copper_support", &plus_grid("minecraft:copper_ingot"))
            .expect("exact jar grid must craft");
        assert_eq!(got.output, "createdeco:copper_support");
        assert_eq!(got.count, 4);
        assert_eq!(got.consumed, 4);
    }

    #[test]
    fn a_filled_corner_refuses_the_craft() {
        let mut grid = plus_grid("minecraft:iron_ingot");
        grid[0] = Some("minecraft:iron_ingot");
        let err = craft_by_id("iron_support", &grid).expect_err("corner must refuse");
        assert!(
            matches!(err, CraftError::UnexpectedItem { slot: 0, .. }),
            "expected UnexpectedItem at slot 0, got {err:?}"
        );
    }

    #[test]
    fn the_wrong_metal_refuses_the_craft() {
        let err = craft_by_id("iron_support", &plus_grid("minecraft:copper_ingot"))
            .expect_err("copper in the iron recipe must refuse");
        assert!(
            matches!(err, CraftError::WrongIngredient { slot: 1, .. }),
            "expected WrongIngredient at slot 1, got {err:?}"
        );
    }

    #[test]
    fn a_missing_arm_refuses_the_craft() {
        let mut grid = plus_grid("minecraft:copper_ingot");
        grid[5] = None;
        let err = craft_by_id("copper_support", &grid).expect_err("missing arm must refuse");
        assert!(
            matches!(err, CraftError::MissingIngredient { slot: 5 }),
            "expected MissingIngredient at slot 5, got {err:?}"
        );
    }

    #[test]
    fn a_filled_centre_refuses_the_craft() {
        // The jar pattern has an empty centre ("b b"); a fifth ingot there
        // is an unexpected item, exactly as in game.
        let mut grid = plus_grid("minecraft:iron_ingot");
        grid[4] = Some("minecraft:iron_ingot");
        let err = craft_by_id("iron_support", &grid).expect_err("filled centre must refuse");
        assert!(
            matches!(err, CraftError::UnexpectedItem { slot: 4, .. }),
            "expected UnexpectedItem at slot 4, got {err:?}"
        );
    }

    #[test]
    fn zinc_support_is_refused_naming_the_missing_create_reborn_surface() {
        // Upstream zinc_support takes create:zinc_ingot. Our parent port is
        // create_reborn and has landed no zinc ingot, so the craft is refused
        // by name — never silently re-pointed at a vanilla or other-mod item.
        let err = craft_by_id("zinc_support", &plus_grid("create_reborn:zinc_ingot"))
            .expect_err("parent-bound recipe must refuse");
        assert_eq!(
            err,
            CraftError::ParentBound {
                recipe: "zinc_support",
                surface: "create_reborn:zinc_ingot",
            }
        );
        assert_eq!(
            parent_bound_surface("zinc_support"),
            Some("create_reborn:zinc_ingot")
        );
        assert_eq!(
            parent_bound_surface("brass_support"),
            Some("create_reborn:brass_ingot")
        );
        assert_eq!(
            parent_bound_surface("andesite_support"),
            Some("create_reborn:andesite_alloy")
        );
        assert_eq!(
            parent_bound_surface("industrial_iron_support"),
            Some("create_reborn:industrial_iron_block")
        );
        assert_eq!(parent_bound_surface("iron_support"), None);
    }

    #[test]
    fn an_unknown_recipe_id_is_refused_by_name() {
        let err = craft_by_id("nope_support", &plus_grid("minecraft:iron_ingot"))
            .expect_err("unknown id must refuse");
        assert_eq!(
            err,
            CraftError::UnknownRecipe {
                recipe: "nope_support"
            }
        );
    }

    #[test]
    fn bricks_cut_into_every_carried_red_brick_variant_one_for_one() {
        let want = [
            (RedBrick::Corner, "createdeco:corner_red_bricks"),
            (RedBrick::Long, "createdeco:long_red_bricks"),
            (RedBrick::Short, "createdeco:short_red_bricks"),
            (RedBrick::Tiled, "createdeco:tiled_red_bricks"),
        ];
        for (variant, output) in want {
            let got = stonecut(RED_BRICK_INPUT, variant).expect("bricks must cut");
            assert_eq!(got.output, output);
            assert_eq!(got.count, 1);
            assert_eq!(got.consumed, 1);
        }
        assert_eq!(RedBrick::ALL.len(), want.len());
    }

    #[test]
    fn stone_is_refused_by_the_red_brick_stonecutter_naming_the_input() {
        let err = stonecut("minecraft:stone", RedBrick::Corner).expect_err("stone is not carried");
        assert_eq!(
            err,
            CraftError::WrongIngredient {
                slot: 600,
                found: "minecraft:stone",
            }
        );
    }

    #[test]
    fn every_derived_shape_cuts_from_every_carried_base_brick() {
        for variant in RedBrick::ALL {
            for shape in BrickShape::ALL {
                let source = CutSource::Base(variant);
                let got = cut(source, shape).expect("a base must cut every shape");
                assert_eq!(got.output, shape.output());
                assert_eq!(got.consumed, 1);
                assert_eq!(got.count, shape.shape.count());
            }
        }
    }

    #[test]
    fn vanilla_bricks_cut_every_derived_shape() {
        for shape in BrickShape::ALL {
            let source = CutSource::VanillaBricks;
            let got = cut(source, shape).expect("bricks must cut every shape");
            assert_eq!(got.output, shape.output());
            assert_eq!(got.count, shape.shape.count());
        }
    }

    #[test]
    fn a_carried_shape_cuts_only_sibling_shapes_of_its_own_kind_one_for_one() {
        // ALL is variant-major then shape: [corner slab, stairs, wall], ...
        let source = CutSource::Shape(BrickShape::ALL[0]);
        let sibling = BrickShape::ALL[9];
        let wall = BrickShape::ALL[2];
        let got = cut(source, sibling).expect("a slab must cut a sibling slab");
        assert_eq!(got.output, "createdeco:tiled_red_brick_slab");
        assert_eq!(got.count, 1, "a slab source yields one slab");
        let err = cut(source, wall).expect_err("a slab cannot cut a wall");
        assert_eq!(err.to_string(), "cannot cut wall from slab");
        let err = cut(source, BrickShape::ALL[0]).expect_err("no self recipe");
        assert!(matches!(err, CraftError::UnknownRecipe { .. }));
    }

    #[test]
    fn derived_recipe_ids_match_the_jar_stems() {
        let corner_slab = BrickShape::ALL[0];
        let long_stairs = BrickShape::ALL[4];
        let short_wall = BrickShape::ALL[8];
        let tiled_wall = BrickShape::ALL[11];
        let found = recipe_id(corner_slab, CutSource::VanillaBricks);
        let want = "corner_red_brick_slab_from_bricks_stonecutting";
        assert_eq!(found, want);
        let found = recipe_id(long_stairs, CutSource::Base(RedBrick::Corner));
        let want = "long_red_brick_stairs_from_corner_red_bricks_stonecutting";
        assert_eq!(found, want);
        let found = recipe_id(tiled_wall, CutSource::Shape(short_wall));
        let want = "tiled_red_brick_wall_from_short_red_brick_wall_stonecutting";
        assert_eq!(found, want);
    }

    #[test]
    fn the_derived_shape_table_is_twelve_ordered_unique_blocks() {
        let expected = RedBrick::ALL.len() * Shape::ALL.len();
        assert_eq!(BrickShape::ALL.len(), expected);
        for (i, shape) in BrickShape::ALL.iter().enumerate() {
            assert_eq!(shape.index(), i, "ALL order must match index()");
            let earlier = &BrickShape::ALL[..i];
            let duplicate = earlier.iter().any(|other| other.output() == shape.output());
            assert!(!duplicate, "duplicate output at {i}: {shape:?}");
            assert!(shape.output().starts_with("createdeco:"));
        }
    }

    #[test]
    fn bricks_smelt_and_blast_into_one_cracked_red_bricks() {
        for kind in CookKind::ALL {
            let got = cook(COOK_INPUT, kind).expect("bricks must cook");
            assert_eq!(got.output, "createdeco:cracked_red_bricks");
            assert_eq!(got.count, 1);
            assert_eq!(got.consumed, 1);
            assert_eq!(got.ticks, kind.ticks());
            assert_eq!(
                cook_recipe_id(kind),
                format!("cracked_red_bricks_from_bricks_{}", kind.recipe_suffix())
            );
        }
        assert_eq!(CookKind::Smelting.ticks(), 200);
        assert_eq!(CookKind::Blasting.ticks(), 100);
    }

    #[test]
    fn the_furnaces_refuse_any_other_input_naming_slot_300() {
        for kind in CookKind::ALL {
            let err = cook("minecraft:stone", kind).expect_err("stone is not carried");
            assert_eq!(
                err,
                CraftError::WrongIngredient {
                    slot: 300,
                    found: "minecraft:stone",
                }
            );
        }
    }

    #[test]
    fn cracked_bricks_cut_into_their_three_shapes_with_the_jar_counts() {
        let want = [
            (Shape::Slab, "createdeco:cracked_red_brick_slab", 2),
            (Shape::Stairs, "createdeco:cracked_red_brick_stairs", 1),
            (Shape::Wall, "createdeco:cracked_red_brick_wall", 1),
        ];
        for (shape, output, count) in want {
            let got = cut_cracked(CRACKED_RED_BRICKS, shape).expect("cracked bricks must cut");
            assert_eq!(got.output, output);
            assert_eq!(got.count, count);
            assert_eq!(got.consumed, 1);
            assert_eq!(
                cracked_recipe_id(shape),
                format!(
                    "{}_from_cracked_red_bricks_stonecutting",
                    shape.cracked_stem()
                )
            );
        }
        assert_eq!(Shape::Slab.cracked_stem(), "cracked_red_brick_slab");
        assert_eq!(Shape::Stairs.cracked_stem(), "cracked_red_brick_stairs");
        assert_eq!(Shape::Wall.cracked_stem(), "cracked_red_brick_wall");
    }

    #[test]
    fn the_cracked_stonecutter_refuses_any_other_input_naming_slot_600() {
        for shape in Shape::ALL {
            let err = cut_cracked("minecraft:stone", shape).expect_err("stone is not carried");
            assert_eq!(
                err,
                CraftError::WrongIngredient {
                    slot: 600,
                    found: "minecraft:stone",
                }
            );
        }
    }

    #[test]
    fn cracked_brick_shaped_recipes_make_the_jar_counts() {
        let want = [
            (
                CrackedCraft::Slab,
                "createdeco:cracked_red_brick_slab",
                6,
                3,
            ),
            (
                CrackedCraft::Stairs,
                "createdeco:cracked_red_brick_stairs",
                4,
                6,
            ),
            (
                CrackedCraft::Wall,
                "createdeco:cracked_red_brick_wall",
                6,
                6,
            ),
        ];
        for (craft, output, count, consumed) in want {
            let grid = pattern_grid(craft);
            let got = craft_cracked(craft, &grid).expect("exact jar pattern must craft");
            assert_eq!(got.output, output, "{craft:?}");
            assert_eq!(got.count, count, "{craft:?}");
            assert_eq!(got.consumed, consumed, "{craft:?}");
            assert_eq!(craft.recipe(), output.trim_start_matches("createdeco:"));
        }
        // Shaped matching ignores the pattern's offset: a slab in the bottom
        // row (the brief's in-game grid) is the same recipe as the top row.
        let mut bottom = [None; 9];
        for slot in [6usize, 7, 8] {
            bottom[slot] = Some(CRACKED_RED_BRICKS);
        }
        let got = craft_cracked(CrackedCraft::Slab, &bottom).expect("bottom-row slab must craft");
        assert_eq!(got.output, "createdeco:cracked_red_brick_slab");
        assert_eq!(got.count, 6);
        assert_eq!(got.consumed, 3);
    }

    #[test]
    fn cracked_brick_shaped_recipes_refuse_other_items_and_unshaped_grids() {
        // Vanilla bricks in the same grid: the pattern is right, the item is not.
        let mut grid = pattern_grid(CrackedCraft::Slab);
        for slot in [0usize, 1, 2] {
            grid[slot] = Some("minecraft:bricks");
        }
        let err = craft_cracked(CrackedCraft::Slab, &grid).expect_err("vanilla bricks must refuse");
        assert_eq!(
            err,
            CraftError::WrongIngredient {
                slot: 0,
                found: "minecraft:bricks",
            }
        );

        // One extra brick outside the wall pattern is an unexpected item.
        let mut grid = pattern_grid(CrackedCraft::Wall);
        grid[6] = Some(CRACKED_RED_BRICKS);
        let err = craft_cracked(CrackedCraft::Wall, &grid).expect_err("extra brick must refuse");
        assert!(
            matches!(err, CraftError::UnexpectedItem { slot: 6, .. }),
            "expected UnexpectedItem at slot 6, got {err:?}"
        );

        // A hole in the stairs pattern names the missing cell.
        let mut grid = pattern_grid(CrackedCraft::Stairs);
        grid[4] = None;
        let err = craft_cracked(CrackedCraft::Stairs, &grid).expect_err("hole must refuse");
        assert_eq!(err, CraftError::MissingIngredient { slot: 4 });

        // An empty grid misses the first pattern cell.
        let empty: [Option<&'static str>; 9] = [None; 9];
        let err = craft_cracked(CrackedCraft::Slab, &empty).expect_err("empty grid must refuse");
        assert_eq!(err, CraftError::MissingIngredient { slot: 0 });
    }

    #[test]
    fn a_netherite_ingot_breaks_into_nine_nuggets_in_any_grid_cell() {
        for slot in 0..9 {
            let mut grid: [Option<&'static str>; 9] = [None; 9];
            grid[slot] = Some(NETHERITE_INGOT);
            let got = craft_shapeless(ShapelessCraft::NetheriteNugget, &grid)
                .expect("one ingot anywhere must craft");
            assert_eq!(got.output, "createdeco:netherite_nugget", "slot {slot}");
            assert_eq!(got.count, 9, "slot {slot}");
            assert_eq!(got.consumed, 1, "slot {slot}");
        }
        assert_eq!(ShapelessCraft::ALL, [ShapelessCraft::NetheriteNugget]);
        assert_eq!(
            ShapelessCraft::NetheriteNugget.recipe(),
            "netherite_nugget_from_netherite_ingot"
        );
    }

    #[test]
    fn the_netherite_nugget_recipe_refuses_scrap_extra_items_and_an_empty_grid() {
        // Netherite scrap is not the ingredient, wherever it sits.
        let mut grid: [Option<&'static str>; 9] = [None; 9];
        grid[4] = Some("minecraft:netherite_scrap");
        let err =
            craft_shapeless(ShapelessCraft::NetheriteNugget, &grid).expect_err("scrap must refuse");
        assert_eq!(
            err,
            CraftError::WrongIngredient {
                slot: 4,
                found: "minecraft:netherite_scrap",
            }
        );

        // One ingot plus any second item refuses naming the extra cell.
        grid = [None; 9];
        grid[2] = Some(NETHERITE_INGOT);
        grid[7] = Some(NETHERITE_INGOT);
        let err = craft_shapeless(ShapelessCraft::NetheriteNugget, &grid)
            .expect_err("a second item must refuse");
        assert_eq!(
            err,
            CraftError::UnexpectedItem {
                slot: 7,
                found: NETHERITE_INGOT,
            }
        );

        // An empty grid has nothing to break.
        let empty: [Option<&'static str>; 9] = [None; 9];
        let err = craft_shapeless(ShapelessCraft::NetheriteNugget, &empty)
            .expect_err("empty grid must refuse");
        assert_eq!(err, CraftError::MissingIngredient { slot: 0 });
    }

    #[test]
    fn a_copper_door_and_a_redstone_torch_lock_into_one_door_in_any_two_cells() {
        for (door_cell, torch_cell) in [(0usize, 4usize), (4, 0), (2, 6), (8, 1)] {
            let mut grid: [Option<&'static str>; 9] = [None; 9];
            grid[door_cell] = Some("minecraft:copper_door");
            grid[torch_cell] = Some("minecraft:redstone_torch");
            let got = lock_door(DoorLock::Copper, &grid).expect("door + torch must lock");
            assert_eq!(
                got.output, "createdeco:locked_copper_door",
                "{door_cell}/{torch_cell}"
            );
            assert_eq!(got.count, 1, "{door_cell}/{torch_cell}");
            assert_eq!(got.consumed, 2, "{door_cell}/{torch_cell}");
        }
        assert_eq!(DoorLock::ALL, [DoorLock::Copper]);
        assert_eq!(DoorLock::Copper.door(), "minecraft:copper_door");
        assert_eq!(DoorLock::Copper.torch(), "minecraft:redstone_torch");
        assert_eq!(DoorLock::Copper.recipe(), "locked_copper_door");
    }

    #[test]
    fn the_locked_door_recipe_refuses_lone_extras_duplicates_and_an_empty_grid() {
        // A copper door alone misses the torch.
        let mut grid: [Option<&'static str>; 9] = [None; 9];
        grid[4] = Some("minecraft:copper_door");
        let err = lock_door(DoorLock::Copper, &grid).expect_err("door alone must refuse");
        assert_eq!(err, CraftError::MissingIngredient { slot: 0 });

        // A redstone torch alone misses the door.
        grid = [None; 9];
        grid[3] = Some("minecraft:redstone_torch");
        let err = lock_door(DoorLock::Copper, &grid).expect_err("torch alone must refuse");
        assert_eq!(err, CraftError::MissingIngredient { slot: 0 });

        // An item that is neither refuses by name at its own cell.
        grid = [None; 9];
        grid[0] = Some("minecraft:copper_door");
        grid[4] = Some("minecraft:redstone_torch");
        grid[7] = Some("minecraft:iron_door");
        let err = lock_door(DoorLock::Copper, &grid).expect_err("iron door must refuse");
        assert_eq!(
            err,
            CraftError::WrongIngredient {
                slot: 7,
                found: "minecraft:iron_door",
            }
        );

        // A second copper door is one too many.
        grid = [None; 9];
        grid[0] = Some("minecraft:copper_door");
        grid[4] = Some("minecraft:redstone_torch");
        grid[8] = Some("minecraft:copper_door");
        let err = lock_door(DoorLock::Copper, &grid).expect_err("two doors must refuse");
        assert_eq!(
            err,
            CraftError::UnexpectedItem {
                slot: 8,
                found: "minecraft:copper_door",
            }
        );

        // An empty grid has nothing to lock.
        let empty: [Option<&'static str>; 9] = [None; 9];
        let err = lock_door(DoorLock::Copper, &empty).expect_err("empty grid must refuse");
        assert_eq!(err, CraftError::MissingIngredient { slot: 0 });
    }

    #[test]
    fn iron_sheet_metal_stays_blocked_on_the_create_reborn_plate_surface() {
        assert_eq!(
            parent_bound_surface("iron_sheet_metal"),
            Some("create_reborn:iron_sheet")
        );
        let empty: [Option<&'static str>; 9] = [None; 9];
        let err = craft_by_id("iron_sheet_metal", &empty).expect_err("parent-bound must refuse");
        assert_eq!(
            err,
            CraftError::ParentBound {
                recipe: "iron_sheet_metal",
                surface: "create_reborn:iron_sheet",
            }
        );
    }
}
